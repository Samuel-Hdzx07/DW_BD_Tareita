"""ETL reproducible de Gapminder a SQLite. Solo biblioteca estándar de Python."""
import csv
from contextlib import closing
import math
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RAW = ROOT / 'data/raw/gapminder.csv'
DB = ROOT / 'data/warehouse/gapminder.sqlite'
SCHEMA = ROOT / 'sql/esquema.sql'

def main():
    # 1. Extracción
    with RAW.open(encoding='utf-8', newline='') as archivo:
        raw = list(csv.DictReader(archivo))
    # 2. Transformación: tipado, dimensiones, validación y clave de negocio.
    paises, anios, hechos = {}, set(), {}
    for r in raw:
        iso, pais, continente = r['iso_alpha'].strip(), r['country'].strip(), r['continent'].strip()
        anio, pob, iso_num = int(r['year']), int(r['pop']), int(r['iso_num'])
        vida, pib = float(r['lifeExp']), float(r['gdpPercap'])
        # Corrección de códigos duplicados en el extracto Plotly (ONU M49).
        if pais == "Korea, Dem. Rep.":
            iso, iso_num = "PRK", 408
        if not all((iso, pais, continente)) or not (pob > 0 and math.isfinite(vida) and vida > 0 and math.isfinite(pib) and pib > 0):
            raise ValueError(f'Registro inválido: {r}')
        if not (1952 <= anio <= 2007 and (anio-1952)%5 == 0):
            raise ValueError(f'Año inesperado: {anio}')
        atributos = (pais, continente, iso_num)
        if iso in paises and paises[iso] != atributos:
            raise ValueError(f'Inconsistencia en país: {iso}')
        paises[iso] = atributos
        anios.add(anio)
        clave = (iso, anio)
        if clave in hechos:
            raise ValueError(f'Clave duplicada: {clave}')
        hechos[clave] = (pob, vida, pib)
    if len(hechos) != len(paises)*len(anios):
        raise ValueError('Panel país-año incompleto')
    # 3. Carga: claves sustitutas estables, dimensiones y hechos.
    DB.parent.mkdir(parents=True, exist_ok=True)
    tmp = DB.with_suffix('.tmp')
    tmp.unlink(missing_ok=True)
    try:
        with closing(sqlite3.connect(tmp)) as con, con:
            con.executescript(SCHEMA.read_text(encoding='utf-8'))
            pids = {iso: i for i, iso in enumerate(sorted(paises), 1)}
            tids = {anio: i for i, anio in enumerate(sorted(anios), 1)}
            con.executemany('INSERT INTO dim_pais VALUES (?,?,?,?,?)',
                [(pids[iso], p, c, iso, n) for iso,(p,c,n) in paises.items()])
            con.executemany('INSERT INTO dim_tiempo VALUES (?,?,?)',
                [(tids[a], a, a//10*10) for a in sorted(anios)])
            con.executemany('INSERT INTO fact_indicadores VALUES (?,?,?,?,?)',
                [(pids[iso], tids[a], *v) for (iso,a),v in hechos.items()])
            assert con.execute('PRAGMA foreign_key_check').fetchall() == []
            assert con.execute('PRAGMA integrity_check').fetchone()[0] == 'ok'
            assert con.execute('SELECT COUNT(*) FROM fact_indicadores').fetchone()[0] == len(raw)
        tmp.replace(DB)
    finally:
        tmp.unlink(missing_ok=True)
    print(f'ETL correcto: {len(raw)} hechos, {len(paises)} países, {len(anios)} años.')
    print(f'Base de datos: {DB}')

if __name__ == '__main__':
    main()
