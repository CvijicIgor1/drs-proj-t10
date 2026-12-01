import time
from app import create_app

app = create_app()

CHECK_INTERVAL_SECONDS = 30 * 60  # provera nevremena na 30 min

if __name__ == "__main__":
    with app.app_context():
        while True:
            # TODO: provera prognoze za staze sa pratiocima (weather service)
            print("worker tick")
            time.sleep(CHECK_INTERVAL_SECONDS)
