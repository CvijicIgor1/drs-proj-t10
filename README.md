# drs-proj-t10

## Pokretanje
1. Kloniraj repo: `git clone https://github.com/CvijicIgor1/drs-proj-t10.git`
2. Uđi u folder: `cd drs-proj-t10`
3. Napravi `.env`: `cp .env.example .env` i popuni vrednosti
4. Pokreni: `docker compose up --build`

Klijent: http://localhost:5173
Engine: http://localhost:5000/api/health

## Virtuelno okruženje (rad bez Dockera, za Engine)
```
cd engine
python -m venv venv
venv\Scripts\activate      # Linux/macOS: source venv/bin/activate
pip install -r requirements.txt
```