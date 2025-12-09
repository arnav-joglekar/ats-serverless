# ATS Integration Microservice

A Flask-based microservice acting as a middleware for Workable ATS, designed for AWS Lambda deployment via Serverless Framework.

## Setup

1.  **Prerequisites**:
    *   Python 3.9+
    *   Node.js & npm (for Serverless plugins)
    *   Serverless Framework (installed globally or via npm)

2.  **Install Python Dependencies**:
    ```bash
    pip install -r requirements.txt
    ```

3.  **Install Serverless Plugins**:
    ```bash
    npm install
    ```

4.  **Environment Variables**:
    Ensure you have a `.env` file in the root directory with:
    ```
    WORKABLE_API_KEY=your_key_here
    WORKABLE_SUBDOMAIN=your_subdomain
    ```

## Running Locally

Use `serverless-offline` to run the API locally:

```bash
serverless offline
```
OR
```bash
sls offline
```

The API will be available at `http://localhost:3000`.

## Endpoints

*   `GET /jobs`: List open jobs.
*   `POST /candidates`: Create a candidate.
*   `GET /applications?job_id={id}`: List applications for a job.
