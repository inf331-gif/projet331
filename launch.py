import subprocess
import sys

MICROSERVICES = {
    "auth": {"path": "auth_service/app", "port": 8001},
    "ocr": {"path": "ocr_service/app", "port": 8002},
    "blockchain": {"path": "blockchain_service/app", "port": 8003},
    "ml": {"path": "ml_service/app", "port": 8004},
    "patient": {"path": "patient_service/app", "port": 8005}
}

def launch_service(name):
    service = MICROSERVICES.get(name)
    if not service:
        print(f"Service '{name}' inconnu. Services disponibles : {list(MICROSERVICES.keys())}")
        return

    print(f"Lancement de {name} sur le port {service['port']}...")
    subprocess.run([
        "uvicorn",
        "main:app",
        "--reload",
        "--host", "0.0.0.0",
        "--port", str(service["port"]),
        "--app-dir", service["path"]
    ])

def launch_all():
    processes = []
    for name, service in MICROSERVICES.items():
        print(f"Lancement de {name} sur le port {service['port']}...")
        p = subprocess.Popen([
            "uvicorn",
            "main:app",
            "--reload",
            "--host", "0.0.0.0",
            "--port", str(service["port"]),
            "--app-dir", service["path"]
        ])
        processes.append(p)
    # attendre que les processus se terminent (CTRL+C pour stopper)
    for p in processes:
        p.wait()

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage : python launch.py [nom_service|all]")
        print(f"Services disponibles : {list(MICROSERVICES.keys())} ou 'all'")
        sys.exit(1)

    target = sys.argv[1].lower()
    if target == "all":
        launch_all()
    else:
        launch_service(target)
