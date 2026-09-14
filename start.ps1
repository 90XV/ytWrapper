python -m venv venv
.\venv\Scripts\activate
pip install -r backend\requirements.txt
uvicorn backend.main:app --reload
