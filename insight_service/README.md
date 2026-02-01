# CarInsight - Insight Microservice

This is a lightweight FastAPI-based microservice for managing vehicle-related insights such as service dates, STK, and other maintenance entries. It uses DynamoDB as the backend storage.

---

## 🚀 Getting Started

### 1. Clone the repository

```bash
git clone https://github.com/your-username/carinsight-insight-service.git
cd carinsight-insight-service
```

### 2. Install Dependencies and required packages

```bash
pip install fastapi boto3 uvicorn
```

Or if you have a `requirements.txt` file:

```bash
pip install -r requirements.txt
```

### 3. Run the Server

```bash
uvicorn main:app --reload
```

Available at:

```bash
http://127.0.0.1:8000
```
