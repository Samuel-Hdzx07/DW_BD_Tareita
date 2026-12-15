"""Ejecuta las seis consultas y exporta cada resultado como CSV."""
import csv
import sqlite3
from pathlib import Path
ROOT = Path(__file__).resolve().parent
DB = ROOT / 'data/warehouse/gapminder.sqlite'
OUT = ROOT / 'resultados'

def main():
    OUT.mkdir(exist_ok=True)
    sql = (ROOT/'sql/consultas.sql').read_text(encoding='utf-8')
    with sqlite3.connect(DB) as con:
        for i, consulta in enumerate(filter(str.strip, sql.split(';')), 1):
            cursor = con.execute(consulta)
            filas = cursor.fetchall()
            with (OUT/f'consulta_{i:02d}.csv').open('w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow([c[0] for c in cursor.description])
                writer.writerows(filas)
            print(f'Consulta {i}: {len(filas)} filas')

if __name__ == '__main__':
    main()
