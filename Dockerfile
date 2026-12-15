FROM python:3.11-slim
WORKDIR /lab
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY *.py databases.lock.json ./
COPY .streamlit .streamlit
CMD ["python","-m","uvicorn","api:app","--host","0.0.0.0","--port","8765"]
