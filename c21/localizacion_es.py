"""Presentación en español. Conserva intactos el snapshot, AST y citas."""
import re
from copy import deepcopy
from functools import lru_cache
import json
from pathlib import Path

_UNITS = {
    '% GDP': '% del PIB',
    '% GDP central government': '% del PIB (gobierno central)',
    '% GDP general government EDP': '% del PIB (administraciones públicas, procedimiento de déficit excesivo)',
    '% annual': '% anual',
    '% annual HICP': '% anual del IPCA',
    '% labor force': '% de la población activa',
    '% labor force age15-74': '% de la población activa (15-74 años)',
    '% labor force modeled ILO': '% de la población activa (estimación modelizada de la OIT)',
    '% real lending rate': '% del tipo de interés real de los préstamos',
    '2011 international $/person': 'dólares internacionales de 2011 por habitante',
    'LCU per USD period average': 'moneda local por USD (promedio del periodo)',
    'USD constant 2015': 'USD constantes de 2015',
    'USD constant 2015/person': 'USD constantes de 2015 por habitante',
    'USD current': 'USD corrientes',
    'USD current/person': 'USD corrientes por habitante',
    'USD per EUR': 'USD por EUR',
    'USD/barrel': 'USD por barril',
    'billion USD SA': 'miles de millones de USD, desestacionalizados',
    'billion USD SAAR': 'miles de millones de USD, tasa anual desestacionalizada',
    'billion chained 2017 USD SAAR': 'miles de millones de USD encadenados de 2017, tasa anual desestacionalizada',
    'billions of chained 2017 USD': 'miles de millones de USD encadenados de 2017',
    'births per woman': 'nacimientos por mujer',
    'constant 2021 international $ per employed': 'dólares internacionales constantes de 2021 por persona ocupada',
    'constant 2021 international $/person': 'dólares internacionales constantes de 2021 por habitante',
    'index 1982-1984=100 SA': 'índice 1982-1984=100, desestacionalizado',
    'index 2010=100': 'índice 2010=100',
    'index 2017=100 SA': 'índice 2017=100, desestacionalizado',
    'millions of chained 2010 EUR': 'millones de EUR encadenados de 2010',
    'percent annual CPI change': 'variación anual del IPC (%)',
    'percent change from previous year': 'variación respecto al año anterior (%)',
    'percent of labour force': '% de la población activa',
    'persons': 'personas',
    'years': 'años',
    '% cumulative': '% acumulado',
    '% change': '% de variación',
    '% CAGR': '% de crecimiento anual compuesto',
    'percentage points': 'puntos porcentuales',
    'ratio': 'cociente (sin unidad)',
}
_STATUS = {
    'supported': 'Con evidencia', 'verified_calculation': 'Cálculo verificado',
    'partial': 'Respuesta parcial', 'insufficient': 'Evidencia insuficiente',
    'pending_semantic_plan': 'Sin modelo conectado',
    'pending_generation': 'Pendiente de generación',
}
_PROVENANCE = {
    'legacy original not bundled': 'Original histórico no incluido',
    'original bundled, exact legacy hash': 'Original incluido, huella histórica exacta',
    'original bundled': 'Original incluido',
    'user original bundled': 'Original aportado incluido',
}
_REGIONS = {'WLD':'Mundo','WORLD':'Mundo','EMU':'Zona euro','EUU':'Unión Europea',
            'EUR':'Europa','ASIA':'Asia','AFR':'África','OCE':'Oceanía',
            'LAC':'América Latina y el Caribe'}
_LANG = {
    'plan': ('Escribe las preguntas de las subtareas y las explicaciones de ambigüedad en español. '
             'Conserva las claves JSON, códigos de indicadores y unidades del catálogo exactamente como se requieren; '
             'las consultas de recuperación documental pueden seguir en inglés.'),
    'answer': ('Escribe en español el texto de cada afirmación (claims[].text) y las limitaciones (unknown). '
               'Conserva cada quote exactamente en el idioma original, sin traducir, y no cambies referencias ni claves JSON. '
               'No añadas hechos, cifras ni inferencias que no estén respaldados.'),
}
def prompt_es(kind, prompt):
    # No añade llamadas ni altera el esquema de respuesta.
    return prompt + '\n\nREQUISITO DE PRESENTACIÓN: ' + _LANG[kind] if kind in _LANG else prompt

def unit_es(unit):
    if not isinstance(unit,str): return unit
    if unit in _UNITS: return _UNITS[unit]
    if unit.startswith('IX ') and 'transform=' in unit:
        return 'Índice (código técnico: '+unit+')'
    if unit.endswith('/person'):
        base=unit[:-7]
        translated=_UNITS.get(base,base)
        return translated+' por habitante'
    return unit

@lru_cache(maxsize=1)
def _iso_names():
    path=Path(__file__).resolve().parents[1]/'data'/'iso_names_es.json'
    try: return json.loads(path.read_text(encoding='utf-8'))
    except (OSError,ValueError): return {}

def geo_es(code,original=''):
    variants=_iso_names().get(code)
    return _REGIONS.get(code) or (variants[-1] if variants else (code or original))

def _metadata_lines(r):
    # Reconstruye exactamente el bloque automático de enrich(); no modifica
    # ninguna afirmación del modelo ni el texto de las fuentes.
    raw=[]; visible=[]
    for c in r.get('components',[]):
        for i in c.get('inputs',[]):
            m=i.get('metadata') or {}
            geo=m.get('geo','')
            indicator=m.get('indicator')
            unit=m.get('unit')
            dataset=m.get('dataset')
            base=m.get('base_year')
            original=f"{m.get('geo_name',geo)} ({geo}) · {indicator} · {unit} · {dataset}"
            if base: original+=' · base '+str(base)
            if m.get('method'): original+='\n'+str(m['method'])
            if m.get('source_url'): original+='\n'+m['source_url']
            if original not in raw: raw.append(original)
            parts=[f'{geo_es(geo,m.get("geo_name",""))} ({geo})' if geo else '',
                   str(indicator or ''),str(unit_es(unit) or ''),str(dataset or '')]
            if base: parts.append(f'Año base: {base}')
            localized=' · '.join(p for p in parts if p)
            # Original, método y URL permanecen en Metodología y datos originales.
            if localized and localized not in visible: visible.append(localized)
    return raw,visible

def answer_es(r):
    text=r.get('answer','') or ''
    raw,visible=_metadata_lines(r)
    if raw and visible:
        marker='\n\nSeries y fuentes\n'+'\n'.join(raw)
        if marker in text:
            prefix,sep,suffix=text.rpartition(marker)
            text=prefix+'\n\nSeries y fuentes\n'+'\n'.join(visible)+suffix
    # Sólo sustituir unidades de resultados cuantitativos al final de las filas
    # numéricas. No aplicar reemplazos generales a párrafos o citas.
    for c in r.get('components',[]):
        if c.get('kind')!='quant': continue
        unit=c.get('unit')
        localized=unit_es(unit)
        if not isinstance(unit,str) or not unit or unit==localized: continue
        for row in c.get('rows',[]):
            value=str(row.get('value',''))
            if not value: continue
            text=re.sub(r'(?m)(?<![\w/])'+re.escape(value)+r' '+re.escape(unit)+r'(?=\s*$)',
                        lambda match: value+' '+localized,text)
    return text

def public_es(r):
    # Los objetos brutos no se tocan, exportación JSON y auditoría preservadas.
    view=deepcopy(r)
    view['answer_es']=answer_es(r)
    for c in view.get('components',[]):
        if c.get('unit') is not None: c['unit_es']=unit_es(c['unit'])
        for i in c.get('inputs',[]):
            m=i.get('metadata') or {}
            i['unit_es']=unit_es(m.get('unit'))
            i['geo_name_es']=geo_es(m.get('geo',i.get('geo','')),m.get('geo_name',''))
        for e in c.get('citations',[]):
            tag=e.get('provenance_status')
            e['provenance_status_es']=_PROVENANCE.get(tag,tag)
    return view

def excel_es(r):
    view=deepcopy(r)
    view['answer']=answer_es(r)
    view['status']=_STATUS.get(r.get('status'),r.get('status'))
    # El Excel conserva la ficha metodológica original además de la vista en español.
    raw,visible=_metadata_lines(r)
    if raw and '\n\nSeries y fuentes\n'+'\n'.join(raw) in (r.get('answer') or ''):
        view['answer']+='\n\nFicha original de las series (idioma de la fuente)\n'+'\n'.join(raw)
    return view
