# MT5 Trading Bot

A sophisticated automated trading bot for MetaTrader 5 (MT5) with a RESTful API, job scheduling, and comprehensive database management.

## 🚀 Features

- **Automated Trading**: Scheduled trading jobs with configurable strategies
- **MetaTrader 5 Integration**: Real-time market data and order execution
- **RESTful API**: Complete CRUD operations for trading jobs
- **Job Scheduling**: APScheduler-based job management with cron expressions
- **Database Management**: SQLite/SQLAlchemy with Alembic migrations
- **Real-time Logging**: Structured logging with request tracking
- **Error Handling**: Comprehensive error handling and job history tracking

## 📋 Prerequisites

- Python 3.12+
- MetaTrader 5 terminal installed
- MT5 account credentials (demo or live)
- UV package manager (recommended) or pip

## 🛠️ Installation

### 1. Clone the Repository
```bash
git clone <repository-url>
cd mt5-trading-bot
```

### 2. Install Dependencies
```bash
# Using UV (recommended)
uv sync

# Or using pip
pip install -r requirements.txt
```

### 3. Environment Setup
Copy the environment template and configure your settings:
```bash
cp .env.example .env
```

Edit `.env` with your MT5 credentials:
```env
MT5_USER=your_account_number
MT5_PASSWORD=your_password
MT5_SERVER=your_broker_server
DEBUG=true
TIMEZONE=UTC
```

### 4. Database Migration
Initialize and run database migrations:
```bash
# Initialize Alembic (if not already done)
alembic init alembic

# Run migrations to create tables
alembic upgrade head
```

## 🗄️ Database Management

### Creating New Migrations
When you modify models, create a new migration:
```bash
alembic revision --autogenerate -m "your_migration_description"
```

### Running Migrations
```bash
# Upgrade to latest version
alembic upgrade head

# Upgrade to specific revision
alembic upgrade <revision_id>

# Downgrade to previous version
alembic downgrade -1

# Show current revision
alembic current

# Show migration history
alembic history
```

### Reset Database
```bash
# Downgrade all migrations
alembic downgrade base

# Re-run all migrations
alembic upgrade head
```

## 🚀 Running the Application

### Development Mode
```bash
python main.py
```

The API will be available at `http://localhost:5000`

## 📚 API Documentation

### Base URL
```
http://localhost:5000/api/v1
```

### Health Check
```http
GET /health-check
```

**Response:**
```json
{
    "status": "healthy",
    "timestamp": "2025-09-15T10:30:00Z"
}
```

### Jobs Management

#### Get All Jobs
```http
GET /api/v1/jobs
```

**Response:**
```json
[
    {
        "id": "1",
        "title": "EURUSD Trading Bot",
        "description": "Automated EURUSD trading strategy",
        "scheduler_id": "uuid-string",
        "cron_expression": "0 9 * * 1-5",
        "active": true,
        "next_run": "2025-09-16T09:00:00Z",
        "created_at": "2025-09-15T10:00:00Z",
        "updated_at": "2025-09-15T10:00:00Z",
        "histories": []
    }
]
```

#### Create New Job
```http
POST /api/v1/jobs
Content-Type: application/json

{
    "title": "XAUUSD Trading Bot",
    "description": "Gold trading strategy",
    "cron_expression": "0 10 * * 1-5",
    "symbol": "XAUUSD"
}
```

**Response:**
```json
{
    "id": "2",
    "title": "XAUUSD Trading Bot",
    "description": "Gold trading strategy",
    "scheduler_id": "generated-uuid",
    "cron_expression": "0 10 * * 1-5",
    "active": true,
    "next_run": "2025-09-16T10:00:00Z",
    "created_at": "2025-09-15T10:30:00Z",
    "updated_at": "2025-09-15T10:30:00Z"
}
```

#### Get Specific Job
```http
GET /api/v1/jobs/{job_id}
```

#### Update Job
```http
PUT /api/v1/jobs/{job_id}
Content-Type: application/json

{
    "title": "Updated EURUSD Bot",
    "cron_expression": "0 8 * * 1-5",
    "active": true
}
```

#### Delete Job
```http
DELETE /api/v1/jobs/{job_id}
```

**Response:**
```json
{
    "result": true
}
```

### Cron Expression Examples

| Expression | Description |
|------------|-------------|
| `0 9 * * 1-5` | Every weekday at 9:00 AM |
| `0 */4 * * *` | Every 4 hours |
| `30 9,15 * * 1-5` | 9:30 AM and 3:30 PM on weekdays |
| `0 9 * * 1` | Every Monday at 9:00 AM |
| `*/15 9-17 * * 1-5` | Every 15 minutes during market hours |

## 🔧 Configuration

### Settings (.env)
```env
# MT5 Connection
MT5_USER=your_account_number
MT5_PASSWORD=your_password
MT5_SERVER=broker_server_name

# Application
DEBUG=false
TIMEZONE=UTC

# Database (optional - defaults to SQLite)
DATABASE_URL=sqlite:///./mt5_trading.db
```

### Trading Bot Configuration
The bot uses random buy/sell signals by default. To integrate real trading signals:

1. Modify `src/commons/trading_bot/bot.py`
2. Replace `_make_random_trade_decision()` with your signal provider
3. Update the trading logic in `_execute_buy_order()` and `_execute_sell_order()`

## 📊 Project Structure

```
mt5-trading-bot/
├── src/
│   ├── commons/           # Shared utilities
│   │   ├── configs/       # Configuration management
│   │   ├── db/           # Database session management
│   │   ├── handlers/     # Logging and error handlers
│   │   ├── scheduler.py  # APScheduler management
│   │   ├── trade_client/ # MT5 client implementation
│   │   └── trading_bot/  # Trading bot logic
│   ├── models/           # SQLAlchemy models
│   ├── routers/          # API endpoints
│   ├── services/         # Business logic
│   ├── validators/       # Request validation
│   ├── enums/            # Enumerations
│   └── utils/            # Utility functions
├── alembic/              # Database migrations
├── main.py               # Application entry point
├── pyproject.toml        # Dependencies
├── .env.example          # Environment template
└── README.md
```

## 🔍 Monitoring & Logging

### Job History
Every job execution is automatically tracked:
- Execution timestamp
- Success/failure status
- Error messages (if any)
- Performance metrics

### Logs
Structured logging with request IDs:
```json
{
    "time": "2025-09-15 10:30:00",
    "level": "INFO",
    "message": "Trading bot started for symbol: EURUSD",
    "request_id": "abc123",
    "module": "trading_bot"
}
```

## 🛡️ Error Handling

The application includes comprehensive error handling:
- MT5 connection failures
- Invalid trading parameters
- Database transaction rollbacks
- Scheduler job failures
- API validation errors

## 🔐 Security Considerations

- Store MT5 credentials in environment variables
- Use proper authentication for production APIs
- Implement rate limiting for API endpoints
- Monitor trading activity and set position limits
- Use demo accounts for testing

## 🚀 Production Deployment

1. **Use environment variables** for all sensitive configuration
2. **Set up proper logging** with log rotation
3. **Implement monitoring** and alerting
4. **Use reverse proxy** (nginx) for API access
5. **Set up backup strategy** for database
6. **Implement circuit breakers** for external API calls

## 🐛 Troubleshooting

### Common Issues

**MT5 Connection Failed:**
- Verify MT5 terminal is running
- Check credentials in .env file
- Ensure MT5 allows automated trading

**Database Locked Error:**
- Check for long-running transactions
- Restart the application
- Run `alembic upgrade head`

**Symbol Not Found:**
- Ensure symbol exists in your broker
- Check if symbol is added to Market Watch
- Verify symbol naming convention

### Debug Mode
Enable debug logging:
```env
DEBUG=true
```

## 📈 Contributing

1. Fork the repository
2. Create feature branch: `git checkout -b feature/new-feature`
3. Commit changes: `git commit -am 'Add new feature'`
4. Push to branch: `git push origin feature/new-feature`
5. Submit pull request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## ⚠️ Disclaimer

This software is for educational and research purposes. Trading involves significant risk of loss. Use at your own risk and never trade with money you cannot afford to lose.
