"""INF-06: selected source-bound examples; no study execution or scoring."""
from decimal import Decimal, localcontext
from fractions import Fraction
import hashlib
import html
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
E=lambda value:html.escape(str(value),quote=True)

def paragraph(text,cls='x-caption'):
    return '<p class="'+cls+'" data-evidence="main-real-examples">'+E(text)+'</p>'

def load_examples():
    raw=(HERE/'main-study-examples.json').read_bytes()
    sources=json.loads((HERE/'evidence-sources.json').read_bytes())['sources']
    bound=next(s for s in sources if s['id']=='main-real-examples')
    if hashlib.sha256(raw).hexdigest()!=bound['sha256']:
        raise ValueError('Example content changed without its source binding')
    data=json.loads(raw)
    roster=json.loads((HERE/'main-study-roster.json').read_bytes())['tasks']
    lanes={(r['case'],r['lane']) for r in roster}
    rows=data['examples']
    if len(rows)!=39 or len({r['case'] for r in rows})!=39:
        raise ValueError('Changed example membership requires review')
    for row in rows:
        if (row['case'],row['group']) not in lanes:raise ValueError('Example outside declared study roster')
        if row['column_count']!=len(row['original_columns']) or not set(row['preview_columns'])<=set(row['original_columns']):
            raise ValueError('Example column identity changed')
        for preview in row['preview_rows']:
            if not 1<=preview['row']<=row['row_count'] or len(preview['values'])!=len(row['preview_columns']):
                raise ValueError('Invalid example row selection')
    cues={r['condition']:r for r in data['information_conditions']}
    if set(cues)!={'B0','B1','H0','H1'} or cues['H0']['analytic_record']!=cues['H1']['analytic_record']:
        raise ValueError('Information examples changed the matched fact')
    core=next(r for r in rows if r['case']=='C0m01')
    if any(r['same_csv_sha256']!=core['csv_sha256'] for r in cues.values()):
        raise ValueError('Information conditions no longer share the original CSV')
    return data

def rounded(value):
    if value=='':return '<span class="x-missing" title="Empty field in the saved CSV">not recorded</span>'
    with localcontext() as context:
        context.prec=max(50,len(value)+8)
        number=Decimal(value)
        shown=format(number,'.3f') if number.is_finite() else value
    return '<span title="'+E(value)+'">'+E(shown)+'</span>'

def preview_table(row,limit=5):
    columns=row['preview_columns'][:limit]
    body='<div class="x-table-scroll" tabindex="0" role="region" aria-label="Saved data excerpt"><table><caption>Selected input rows · '+str(len(columns))+' of '+str(row['column_count'])+' columns</caption><thead><tr><th scope="col">Row</th>'+''.join('<th scope="col">'+E(c)+'</th>' for c in columns)+'</tr></thead><tbody>'
    for sample in row['preview_rows']:
        body+='<tr><th scope="row">'+str(sample['row'])+'</th>'+''.join('<td>'+rounded(value)+'</td>' for value in sample['values'][:limit])+'</tr>'
    return body+'</tbody></table></div>'

def picker(key,items):
    return '<label class="x-picker" for="example-choice-'+key+'">Choose an example<select id="example-choice-'+key+'" data-example-choice>'+''.join('<option value="'+str(i)+'">'+E(title)+'</option>' for i,title in enumerate(items))+'</select></label>'

def gallery(data,group):
    rows=[r for r in data['examples'] if r['group']==group]
    title={'core':'A real saved core dataset','harder':'Real larger-case inputs','measured':'Real recorded-data inputs','frontier':'Real assumption-challenge inputs'}[group]
    body='<section class="x-gallery" data-example-gallery><span class="x-eyebrow">'+title+'</span>'+picker(group,[r['title'] for r in rows])
    for i,row in enumerate(rows):
        body+='<div class="x-example-panel" data-example-panel="'+str(i)+'"'+(' hidden' if i else '')+'><div class="x-example-facts"><span>'+format(row['row_count'],',')+' rows</span><span>'+str(row['column_count'])+' quantities</span><span>Saved input</span></div>'
        body+=paragraph(row['description'])+preview_table(row,5 if group=='core' else 3)
        if row.get('native_material_kind')=='study_binary':
            body+=paragraph('Table view of saved binary input; displayed values are rounded.','x-note')
        else:body+=paragraph('Displayed values rounded; exact selected values are retained in the example record.','x-note')
        body+='<nav class="x-sources" aria-label="Example references">'+''.join('<a href="'+E(ref['url'])+'">'+E(ref['title'])+'</a>' for ref in row['references'])+'<a href="./main-study-examples.json">Exact excerpt and provenance</a></nav>'
        if row.get('attribution'):body+=paragraph(row['attribution'],'x-credit')
        details=paragraph('Source role: '+row['capture_scope'])
        if row.get('released_dataset'):details+=paragraph('Release: '+row['released_dataset']+'; experiment: '+row['experiment']+'. Selection: '+row['selection_rule'])
        body+='<details class="x-record-detail"><summary>What this example establishes</summary>'+details+'</details></div>'
    return body+'<noscript>'+paragraph('The first example is shown here. All exact excerpts and case definitions are available in the linked example-record JSON.')+'</noscript></section>'

def percent(value):
    number=Fraction(value)*100
    return format(float(number),'.3f').rstrip('0').rstrip('.')+'%'

def information_examples(data):
    by_id={r['condition']:r for r in data['information_conditions']}
    labels=[('B1','Useful record: other quantities fixed'),('H0','Response record: route left open'),('H1','Same record: direct-link interpretation'),('B0','No added record')]
    body='<section class="x-gallery" data-example-gallery><span class="x-eyebrow">Exact saved information conditions · one unchanged dataset</span>'+picker('information',[title for code,title in labels])
    for i,(code,title) in enumerate(labels):
        row=by_id[code];record=row['analytic_record']
        body+='<div class="x-example-panel" data-example-panel="'+str(i)+'"'+(' hidden' if i else '')+'>'
        if record:
            body+=paragraph('Add a probability statement calculated from the known construction rules. Keep the data table unchanged.')
            body+='<div class="x-premise"><strong>Chance that '+E(record['event'].replace('>',' is above '))+'</strong><div><span>'+record['changed_variable']+' set to −0.5</span><b>'+percent(record['low_probability'])+'</b></div><div><span>'+record['changed_variable']+' set to +0.5</span><b>'+percent(record['high_probability'])+'</b></div></div>'
            body+=paragraph('Other quantities fixed at zero: V3, V4, V5.' if code=='B1' else 'Other quantities follow their usual rules; none is held fixed.')
            comment=row['request_text'].split('Interpretive comment (may be mistaken): ',1)[1]
            body+='<blockquote><span>Added interpretation · explicitly allowed to be mistaken</span>'+E(comment)+'</blockquote>'
        else:body+=paragraph('The usual graph-discovery request, without the additional analytic premise.')
        body+='<details class="x-record-detail"><summary>Read the exact saved request</summary><pre>'+E(row['request_text'])+'</pre></details><a class="x-record-link" href="./evidence.html#main-real-examples">Request record and source pins</a></div>'
    return body+'</section>'

def output_examples(data):
    rows=data['output_examples']
    body='<section class="x-gallery" data-example-gallery><span class="x-eyebrow">Saved output fields · same core case, declared conditions</span>'+picker('outputs',[r['product'] for r in rows])
    for i,row in enumerate(rows):
        body+='<div class="x-example-panel" data-example-panel="'+str(i)+'"'+(' hidden' if i else '')+'>'
        body+=paragraph('Five-quantity chain · '+('data-only task; no added information condition.' if row['condition']=='selected_case' else 'with the useful record holding other quantities fixed.'))+'<div class="x-output-fields">'
        for field,matrix in row['fields'].items():
            body+='<figure><figcaption>'+E(field.replace('_',' '))+'</figcaption><table aria-label="Raw saved matrix field"><tbody>'+''.join('<tr>'+''.join('<td class="'+('x-raw-value' if value else 'x-raw-zero')+'">'+str(value)+'</td>' for value in line)+'</tr>' for line in matrix)+'</tbody></table></figure>'
        body+='</div>'+paragraph('These are raw saved fields, not correctness scores. Interpreting their directions requires the selected native representation checks.')+'<a class="x-record-link" href="./main-study-examples.json">Saved field excerpts and exact source records</a></div>'
    return body+'</section>'

def retained_examples(data):
    labels={'CIQ-01':'Probabilities with different origins','CIQ-02':'Fallbacks and partial replies','PYW-01':'A three-way pair choice','PYW-02':'Experts disagree','VAS-01':'An answer with no links','VAS-02':'Valid local graphs, cyclic combined graph','MAT-01':'Initial, constraint and final fields','ACD-01':'Observations that leave two worlds possible','ACD-02':'A requested intervention and returned history','OVR-01':'A proposed edit with conflicting evidence'}
    rows=data['retained_audits'];body='<section class="x-gallery" data-example-gallery><span class="x-eyebrow">Ten retained audit-case definitions · separate from the 725 new tasks</span>'+picker('retained',[labels[r['case']] for r in rows])
    for i,row in enumerate(rows):
        body+='<div class="x-example-panel" data-example-panel="'+str(i)+'"'+(' hidden' if i else '')+'><div class="x-retained-case"><span>Retained subject</span>'+paragraph(row['included_subjects'])+'<span>What Crucis must check</span>'+paragraph(row['question'])+'</div>'+paragraph('Limit: '+row['limits'],'x-note')+'<a class="x-record-link" href="./evidence.html#main-real-examples">Original case-definition record</a></div>'
    return body+'</section>'
