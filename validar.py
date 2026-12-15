"""Pruebas independientes de integridad y reconciliación con la fuente."""
import csv
import sqlite3
from contextlib import closing
from pathlib import Path
ROOT = Path(__file__).resolve().parent
with (ROOT/'data/raw/gapminder.csv').open(encoding='utf-8', newline='') as f:
    fuente = {(r['country'],int(r['year'])): (int(r['pop']),float(r['lifeExp']),float(r['gdpPercap'])) for r in csv.DictReader(f)}
with closing(sqlite3.connect(ROOT/'data/warehouse/gapminder.sqlite')) as con:
    for tabla, esperado in [('dim_pais',142),('dim_tiempo',12),('fact_indicadores',1704)]:
        assert con.execute(f'SELECT COUNT(*) FROM {tabla}').fetchone()[0] == esperado, tabla
        print(f'{tabla}: {esperado} registros, OK')
    assert con.execute('PRAGMA integrity_check').fetchone()[0] == 'ok'
    assert not con.execute('PRAGMA foreign_key_check').fetchall()
    dw = {(p,a):(n,v,g) for p,a,n,v,g in con.execute('SELECT pais,anio,poblacion,esperanza_vida,pib_per_capita FROM vw_indicadores')}
    assert dw == fuente, 'Los indicadores no coinciden con la fuente'
    assert con.execute("SELECT iso_num FROM dim_pais WHERE iso_alpha='PRK'").fetchone() == (408,)
    assert con.execute('SELECT COUNT(DISTINCT continente) FROM dim_pais').fetchone() == (5,)
print('Integridad física, referencial y reconciliación de los 1704 hechos: OK')
