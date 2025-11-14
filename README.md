# Insect Recognition API

This project is an Insect Recognition API built using FastAPI, SQLAlchemy, and PostgreSQL. It utilizes the YOLOv12 model to recognize and classify images of insects into 20 different species.

## Features

- Image upload for insect detection
- Health check endpoint to verify API status
- SQLAlchemy ORM for database interactions
- Pydantic schemas for data validation
- YOLOv12 model for real-time insect recognition

## Project Structure

```
insect-recognition-api
├── src
│   ├── main.py                # Entry point of the application
│   ├── api                    # API related files
│   ├── core                   # Core configuration files
│   ├── db                     # Database related files
│   ├── models                 # SQLAlchemy models
│   ├── schemas                # Pydantic schemas
│   ├── services               # Business logic and services
│   ├── ml                     # Machine learning related files
│   └── utils                  # Utility functions
├── migrations                  # Database migration scripts
├── tests                       # Unit tests
├── .env                        # Environment variables
├── .gitignore                  # Files to ignore in version control
├── requirements.txt            # Project dependencies
├── alembic.ini                 # Alembic configuration
├── Dockerfile                  # Docker image instructions
└── README.md                   # Project documentation
```

## Installation

1. Clone the repository:
   ```
   git clone <repository-url>
   cd insect-recognition-api
   ```

2. Create a virtual environment and activate it:
   ```
   python -m venv venv
   source venv/bin/activate  # On Windows use `venv\Scripts\activate`
   ```

3. Install the required dependencies:
   ```
   pip install -r requirements.txt
   ```

4. Set up the database:
   - Update the `.env` file with your PostgreSQL database credentials.
   - Run the migrations using Alembic:
     ```
     alembic upgrade head
     ```

## Usage

To start the API, run:
```
uvicorn src.main:app --reload
```

You can access the API documentation at `http://127.0.0.1:8000/docs`.

## Contributing

Contributions are welcome! Please open an issue or submit a pull request for any improvements or bug fixes.

## License

This project is licensed under the MIT License. See the LICENSE file for details.