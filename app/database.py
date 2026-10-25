import csv
import os
from typing import List, Dict, Any

def init_csv(filename: str, fieldnames: List[str]):
    """Crea el archivo CSV con sus cabeceras si no existe."""
    if not os.path.exists(filename):
        with open(filename, mode='w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()

def leer_csv(filename: str) -> List[Dict[str, Any]]:
    """Lee todos los registros de un CSV."""
    if not os.path.exists(filename):
        return []
    with open(filename, mode='r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        return list(reader)

def escribir_csv(filename: str, fieldnames: List[str], data: List[Dict[str, Any]]):
    """Sobreescribe el CSV con los datos actualizados."""
    with open(filename, mode='w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(data)

def generar_id(data: List[Dict[str, Any]]) -> int:
    if not data:
        return 1
    return max(int(row['id']) for row in data) + 1