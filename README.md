# Book Management System with AI

An intelligent book management system built with Python, FastAPI, PostgreSQL, Llama3 AI, and AWS cloud infrastructure. The system provides RESTful APIs for managing books, generating AI-powered summaries, and providing ML-based book recommendations.

## Features

- **Book Management**: CRUD operations for books with async database operations
- **Review System**: User reviews and ratings for books
- **AI-Powered Summaries**: Automatic book and review summaries using Llama3
- **ML Recommendations**: Machine learning-based book recommendations
- **Authentication**: JWT-based authentication and authorization
- **AWS Deployment**: Ready for deployment on AWS (ECS, RDS, ElastiCache)
- **CI/CD Pipeline**: Automated testing and deployment with GitHub Actions

## Technology Stack

- **Backend**: FastAPI (Python 3.11+)
- **Database**: PostgreSQL with async SQLAlchemy
- **AI Model**: Llama3 (locally running)
- **ML**: scikit-learn for recommendations
- **Caching**: Redis/AWS ElastiCache
- **Cloud**: AWS (ECS, RDS, S3, ElastiCache)
- **Containerization**: Docker & Docker Compose
- **CI/CD**: GitHub Actions

## Project Structure

```
GEN_AI/
├── app/
│   ├── models/          # Database models and Pydantic schemas
│   ├── routes/          # API endpoints
│   ├── services/        # Business logic (Llama3, ML)
│   ├── utils/           # Utilities (database, auth)
│   └── main.py          # FastAPI application
├── tests/               # Unit and integration tests
├── scripts/             # Utility scripts
├── ml_models/           # Trained ML models
├── aws_config/          # AWS deployment configs
├── .github/workflows/   # CI/CD pipeline
├── requirements.txt     # Python dependencies
└── .env.example         # Environment variables template
```

## Prerequisites

- Python 3.11+
- PostgreSQL 15+
- Redis (optional, for caching)
- Docker & Docker Compose (for containerized deployment)
- AWS Account (for cloud deployment)
- Llama3 model file (GGUF format)

## Installation

### 1. Clone the Repository

```bash
cd GEN_AI
```

### 2. Create Virtual Environment

```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables

```bash
cp .env.example .env
# Edit .env with your configuration
```

### 5. Set Up Database

```bash
# Create PostgreSQL database
createdb bookdb

# Initialize database tables
python scripts/init_db.py
```

### 6. Train ML Model

```bash
python scripts/train_ml_model.py
```

### 7. Download Llama3 Model (Optional)

Download a Llama3 GGUF model and place it in `ml_models/` directory. Update `LLAMA_MODEL_PATH` in `.env`.

## Running the Application

### Local Development

```bash
# Run with uvicorn
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# Or run directly
python -m app.main
```

### Using Docker Compose

```bash
cd aws_config
docker-compose up -d
```

The API will be available at `http://localhost:8000`

## API Documentation

Once the application is running, access:

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

## API Endpoints

### Authentication

- `POST /token` - Get access token

### Books

- `POST /books` - Create a new book
- `GET /books` - Get all books
- `GET /books/{id}` - Get book by ID
- `PUT /books/{id}` - Update book
- `DELETE /books/{id}` - Delete book
- `GET /books/{id}/summary` - Get book summary with ratings

### Reviews

- `POST /books/{id}/reviews` - Add review
- `GET /books/{id}/reviews` - Get all reviews for a book

### Recommendations

- `GET /recommendations` - Get book recommendations

### AI

- `POST /generate-summary` - Generate summary for content

## Authentication

The API uses JWT bearer token authentication. Default test users:

- Username: `admin`, Password: `secret`
- Username: `testuser`, Password: `secret`

Example:

```bash
# Get token
curl -X POST "http://localhost:8000/token" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=admin&password=secret"

# Use token
curl -X GET "http://localhost:8000/books" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

## Testing

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=app --cov-report=html

# Run specific test file
pytest tests/test_books.py -v
```

## AWS Deployment

### Prerequisites

1. AWS Account with appropriate permissions
2. AWS CLI configured
3. ECR repository created
4. RDS PostgreSQL instance
5. ElastiCache Redis cluster (optional)

### Deployment Steps

1. **Build and Push Docker Image**

```bash
# Login to ECR
aws ecr get-login-password --region us-east-1 | docker login --username AWS --password-stdin YOUR_ACCOUNT.dkr.ecr.us-east-1.amazonaws.com

# Build and push
docker build -t book-management -f aws_config/Dockerfile .
docker tag book-management:latest YOUR_ACCOUNT.dkr.ecr.us-east-1.amazonaws.com/book-management:latest
docker push YOUR_ACCOUNT.dkr.ecr.us-east-1.amazonaws.com/book-management:latest
```

2. **Update ECS Task Definition**

Edit `aws_config/ecs-task-definition.json` with your AWS account details.

3. **Deploy to ECS**

```bash
# Register task definition
aws ecs register-task-definition --cli-input-json file://aws_config/ecs-task-definition.json

# Update service
aws ecs update-service --cluster book-management-cluster --service book-management-service --task-definition book-management-system
```

4. **Configure Secrets**

Store sensitive data in AWS Secrets Manager:
- Database URL
- Secret key
- Redis host

### CI/CD Pipeline

The GitHub Actions workflow automatically:
1. Runs tests on push/PR
2. Builds Docker image
3. Pushes to ECR
4. Deploys to ECS (on main branch)

Configure these secrets in GitHub:
- `AWS_ACCESS_KEY_ID`
- `AWS_SECRET_ACCESS_KEY`

## ML Model Training

The recommendation model uses Random Forest to predict book recommendations based on:
- Genre
- Year published
- Average rating
- Review count

To retrain the model:

```bash
python scripts/train_ml_model.py
```

## Llama3 Integration

The system uses Llama3 for:
- Generating book summaries from content
- Creating review summaries

If Llama3 model is not available, the system falls back to mock summaries.

## Performance Optimization

- **Async Operations**: All database operations are asynchronous
- **Connection Pooling**: SQLAlchemy connection pool configured
- **Caching**: Redis caching for recommendations (optional)
- **Indexing**: Database indexes on frequently queried fields

## Security

- JWT-based authentication
- Password hashing with bcrypt
- SQL injection prevention with parameterized queries
- CORS configuration
- Environment-based secrets management

## Monitoring

- Health check endpoint: `/health`
- AWS CloudWatch logs integration
- ECS task health checks

## Troubleshooting

### Database Connection Issues

```bash
# Check PostgreSQL is running
pg_isready

# Verify connection string in .env
echo $DATABASE_URL
```

### Llama3 Model Issues

If you see "Llama model not available" warnings:
1. Download a Llama3 GGUF model
2. Place it in `ml_models/` directory
3. Update `LLAMA_MODEL_PATH` in `.env`

### Docker Issues

```bash
# Check logs
docker-compose logs -f app

# Rebuild containers
docker-compose down
docker-compose up --build
```

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

## License

This project is licensed under the MIT License.

## Support

For issues and questions:
- Create an issue on GitHub
- Check the API documentation at `/docs`

## Roadmap

- [ ] Add book cover image upload to S3
- [ ] Implement full-text search
- [ ] Add user management system
- [ ] Integrate AWS SageMaker for ML model hosting
- [ ] Add GraphQL API
- [ ] Implement rate limiting
- [ ] Add WebSocket support for real-time updates