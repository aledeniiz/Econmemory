"""Partial display only. All mathematical operators keep C20's exact coverage contract."""
from collections import defaultdict
from copy import deepcopy
from decimal import Decimal
from econmemory.quant import Quant,Insufficient

PRIORITY={'WDI':0,'EUROSTAT':1,'UN_WPP2024':2,'MPD2020':3,'MPD2020_REGIONS':3,'FRED':4,'OECD':5,'IMF':6}
SIGNATURE=('dataset','indicator','unit','frequency','base_year')

def signature(s):
    return tuple(s[k] for k in SIGNATURE)

def requested_periods(n):
    ps=n.get('periods')
    return ps if ps is not None else [str(y) for y in range(int(n['start']),int(n['end'])+1)]

class CoverageQuant(Quant):
    def run(self,n,depth=0):
        try:return super().run(n,depth)
        except Insufficient as e:
            # No partial operands for ranking, extrema, growth, means, ratios, etc.
            # Only a well-formed leaf that already failed the exact coverage check.
            if depth!=0 or not isinstance(n,dict) or n.get('op')!='query' or not str(e).startswith('No existe una definición común'):
                raise
            return self.partial_query(n)

    def partial_query(self,n):
        ps=requested_periods(n); gs=n['geos']; freq=n.get('frequency','A')
        # Original Quant.query already validated all AST fields and limits.
        slots=defaultdict(dict)
        for g in gs:
            sql='select * from series where family=? and geo=? and frequency=?'
            params=[n['family'],g,freq]
            for k in ('dataset','unit','base_year'):
                if k in n:sql+=' and '+k+' is ?';params.append(n[k])
            for raw in self.db.execute(sql,params):
                s=dict(raw)
                if s['status']=='estimate_status_unknown' and n.get('allow_estimates') is not True:continue
                rows=[dict(x) for x in self.db.execute('select series,period,value from obs where series=? and period in ('+','.join('?'*len(ps))+') order by period',[s['id'],*ps])]
                if rows:
                    k=signature(s)
                    # Multiple distinct series with identical signature: refuse ambiguity.
                    if g in slots[k]:raise Insufficient('Varias series con la misma definición; no se selecciona arbitrariamente')
                    slots[k][g]=(s,rows)
        if not slots:raise Insufficient('No hay observaciones publicadas para los periodos exactos solicitados')
        # Prefer the same definition across as many requested territories as possible,
        # then the original source preference. Never join distinct datasets/units.
        ranked=sorted(slots,key=lambda k:(-len(slots[k]),PRIORITY.get(k[0],20),str(k)))
        k=ranked[0]
        if len(ranked)>1 and (len(slots[k]),PRIORITY.get(k[0],20))==(len(slots[ranked[1]]),PRIORITY.get(ranked[1][0],20)):
            raise Insufficient('Varias definiciones parciales; especifique dataset, unidad o base')
        rows=[];inputs=[];sources=[];missing={}
        for g in gs:
            selected=slots[k].get(g)
            observed=set()
            if selected:
                s,values=selected;sources.append(s)
                for x in values:
                    r=dict(x,geo=g,value=str(Decimal(str(x['value']))))
                    observed.add(r['period']);rows.append(r);inputs.append(dict(r,metadata=s))
            absent=[p for p in ps if p not in observed]
            if absent:missing[g]=absent
        r=self.result(rows,k[2],inputs,deepcopy(n))
        r.update(status='partial',selected_series=sources,missing_periods=missing,
                 coverage={'observed':len(rows),'requested':len(gs)*len(ps),'definition':dict(zip(SIGNATURE,k))})
        return r

def coverage_note(c):
    if not c.get('missing_periods'):return ''
    missing=[]
    for geo,ps in c['missing_periods'].items():
        years=', '.join(ps[:35])+('… ('+str(len(ps))+' periodos)' if len(ps)>35 else '')
        missing.append(geo+': '+years)
    x=c['coverage']
    return ('Cobertura parcial: '+str(x['observed'])+'/'+str(x['requested'])+' observaciones disponibles de una misma definición. '
            'Periodos sin dato en esa serie: '+'; '.join(missing)+'. No se han interpolado ni estimado valores.')

def show_value(value):
    v=Decimal(str(value))
    if v==0:return '0'
    if abs(v)>=1000000:
        return format(v.quantize(Decimal('0.01')),',f').translate(str.maketrans(',.','.,')).rstrip('0').rstrip(',')
    return format(v.quantize(Decimal('0.01')),'f').rstrip('0').rstrip('.').replace('.',',')

def synthesis(components):
    """Only matching observed query rows. No LLM calculations or causal claims."""
    groups=defaultdict(dict); units={}; conflicts=set()
    for c in components:
        spec=c.get('expression') or {}
        if c.get('kind')!='quant' or spec.get('op')!='query' or not c.get('rows'):continue
        inputs=c.get('inputs',[])
        by={(i.get('geo'),i.get('period')):i.get('metadata') or {} for i in inputs}
        for r in c['rows']:
            m=by.get((r.get('geo'),r.get('period')),{})
            if not all(k in m for k in SIGNATURE) or m.get('status')=='estimate_status_unknown':continue
            k=(m.get('family'),)+signature(m)
            g,p=r['geo'],r['period']; bucket=groups[k].setdefault(g,{})
            v=Decimal(str(r['value']))
            if p in bucket and bucket[p]!=v:conflicts.add(k)
            bucket[p]=v;units[k]=m['unit']
    summaries=[];comparisons=[]
    for k,data in groups.items():
        if k in conflicts:continue
        u=units[k];geos=sorted(data)
        # Comparison only on common observed periods, explicitly scoped.
        if len(geos)>=2 and len(geos)<=12:
            ps=sorted(set.intersection(*(set(data[g]) for g in geos)))
            if not ps:continue
            means={g:sum(data[g][p] for p in ps)/Decimal(len(ps)) for g in geos}
            diffunit='puntos porcentuales' if u.startswith('%') else u
            from .localizacion_es import unit_es,geo_es
            unit=unit_es(u);title='Comparación de la misma serie · '+str(unit)
            if len(ps)>1:
                description='Media aritmética de los '+str(len(ps))+' periodos observados comunes ('+ps[0]+' a '+ps[-1]+'): '
                description+='; '.join(geo_es(g)+': '+show_value(means[g])+' '+unit for g in geos)+'.'
            else:
                description='Valores observados en '+ps[0]+': '+'; '.join(geo_es(g)+': '+show_value(means[g])+' '+unit for g in geos)+'.'
            if len(geos)==2:
                gap=means[geos[0]]-means[geos[1]]
                if gap:
                    best=geos[0] if gap>0 else geos[1];other=geos[1] if gap>0 else geos[0]
                    description+=' '+geo_es(best)+' supera a '+geo_es(other)+' en '+show_value(abs(gap))+' '+unit_es(diffunit)+(' de media.' if len(ps)>1 else '.')
                else:description+=' Ambos tienen el mismo valor'+(' medio.' if len(ps)>1 else '.')
                if len(ps)>1:
                    widest=max(ps,key=lambda p:abs(data[geos[0]][p]-data[geos[1]][p]))
                    description+=' Mayor diferencia absoluta observada: '+widest+' ('+show_value(abs(data[geos[0]][widest]-data[geos[1]][widest]))+' '+unit_es(diffunit)+').'
            summaries.append(description)
            if len(ps)>=2:
                comparisons.append({'title':title,'periods':ps,'unit':unit,'frequency':k[4],'series':[{'name':geo_es(g),'geo':g,'values':[str(data[g][p]) for p in ps]} for g in geos]})
        elif len(geos)==1:
            g=geos[0];ps=sorted(data[g]);vs=data[g]
            if len(ps)<2:continue
            from .localizacion_es import unit_es,geo_es
            unit=unit_es(u);hi=max(vs.values());lo=min(vs.values())
            ymax=', '.join(p for p in ps if vs[p]==hi);ymin=', '.join(p for p in ps if vs[p]==lo)
            summaries.append(geo_es(g)+': del primer al último dato observado ('+ps[0]+'–'+ps[-1]+') pasa de '+show_value(vs[ps[0]])+' a '+show_value(vs[ps[-1]])+' '+unit+'. Máximo observado: '+show_value(hi)+' ('+ymax+'); mínimo observado: '+show_value(lo)+' ('+ymin+').')
    return summaries,comparisons
