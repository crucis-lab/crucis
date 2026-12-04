"""INF-06 / DLV-08..10: a source-bound study explanation, never a study runner."""
import html
import hashlib
import json
from datetime import datetime
from pathlib import Path
from .study_examples import load_examples, gallery, information_examples, output_examples, retained_examples

HERE = Path(__file__).resolve().parent
E = lambda value: html.escape(str(value), quote=True)


def load_data():
    raw = (HERE/'main-study-data.json').read_text(encoding='utf-8')
    data = json.loads(raw)
    sources=json.loads((HERE/'evidence-sources.json').read_text(encoding='utf-8'))['sources']
    bound=next((s for s in sources if s['id']=='main-interim-readout'),None)
    if bound is None or bound['sha256']!=hashlib.sha256(raw.encode()).hexdigest():
        raise ValueError('Study data changed without its source binding')
    core = data['core_design']; interim = data['interim']; conditions = data['conditions']
    if tuple(core[k] for k in ('mechanisms','inputs_per_mechanism','intended_inputs','conditions_per_input','operational_tranches','inputs_per_tranche'))!=(3,10,30,8,5,6):
        raise ValueError('Changed core allocation needs a revised explanation')
    if core['mechanisms']*core['inputs_per_mechanism']!=core['intended_inputs']:
        raise ValueError('Controlled-core membership does not reconcile')
    if core['operational_tranches']*core['inputs_per_tranche']!=core['intended_inputs']:
        raise ValueError('Operational batches do not reconcile')
    ids = [condition['id'] for condition in conditions]
    expected = [product+'_'+condition for product in ('stock','delivery') for condition in ('B0','B1','H0','H1')]
    if ids!=expected or len(ids)!=core['conditions_per_input'] or set(interim['rows'])!=set(ids):
        raise ValueError('Changed workflow/condition meaning needs a revised explanation')
    plan=data['task_plan'];progress=data['progress']
    if sum(panel['tasks'] for panel in plan['panels'])!=725 or plan['prospective_tasks']!=725 or core['full_study_task_total']!=725:
        raise ValueError('Whole-study allocation does not reconcile')
    if plan['retained_audits_separate']!=10 or progress['closed_dispositions']+progress['remaining_tasks']!=725:
        raise ValueError('Retained audits or disposition denominator changed')
    if progress['core_closed']+progress['noncore_closed']!=progress['closed_dispositions']:
        raise ValueError('Closed-disposition account does not reconcile')
    if datetime.fromisoformat(progress['cutoff_pacific'])!=datetime.fromisoformat(progress['cutoff_utc']):
        raise ValueError('Local and UTC cutoff timestamps disagree')
    roster_raw=(HERE/'main-study-roster.json').read_bytes()
    if hashlib.sha256(roster_raw).hexdigest()!=plan['public_roster_sha256']:
        raise ValueError('Changed public roster requires a revised source binding')
    tasks=json.loads(roster_raw)['tasks']
    keys=[r['planning_key'] for r in tasks]
    from collections import Counter
    if len(keys)!=735 or len(set(keys))!=735 or Counter(r['lane'] for r in tasks)!={'core':480,'harder':90,'measured':35,'frontier':120,'fixed':10}:
        raise ValueError('Task roster identities or lane allocation changed')
    core_tasks=[r for r in tasks if r['lane']=='core']
    if Counter(r['product'] for r in core_tasks)!=plan['core_breakdown'] or len({r['case'] for r in core_tasks})!=30:
        raise ValueError('Core product/case join changed')
    if any(len([r for r in core_tasks if r['case']==case])!=16 for case in {r['case'] for r in core_tasks}):
        raise ValueError('A core case no longer has sixteen distinct planned tasks')
    if sum(progress['copilot_slots'][k] for k in ('captured_graphs','auditor_censored','native_no_selected_answer'))!=240:
        raise ValueError('Copilot dispositions do not cover the intended slots')
    counts = {'graphs':0,'auditor_censored':0,'qualified_native_no_selected_answer':0}
    for cells in interim['rows'].values():
        if len(cells)!=len(interim['cases']):raise ValueError('Readout columns do not match cases')
        for cell in cells:
            if cell=='unrun':continue
            if cell=='auditor-censored':counts['auditor_censored']+=1
            elif cell in ('Native deadline','Native exception'):counts['qualified_native_no_selected_answer']+=1
            elif len(cell.split(' / '))==3 and all(x in ('yes','no') for x in cell.split(' / ')[:2]) and cell.split(' / ')[2] in ('yes','no','indeterminate'):
                counts['graphs']+=1
            else:raise ValueError('Unknown readout state')
    counts['original_native_slots_closed']=sum(counts.values())
    if counts!=interim['supplied_counts']:raise ValueError('Readout disagrees with its supplied count account')
    return data


def p(text, *sources, cls=''):
    return '<p'+(' class="'+E(cls)+'"' if cls else '')+' data-evidence="'+E(' '.join(sources))+'">'+E(text)+'</p>'


def evidence(*keys):
    return '<nav class="study-basis" aria-label="Evidence for this section">'+''.join(
        '<a href="./evidence.html#'+E(key)+'">'+E(label)+' ↗</a>' for key,label in keys)+'</nav>'


def section(ident, number, title, copy):
    return '<section class="study-section" id="'+ident+'"><div class="study-step">'+number+'</div><div class="study-section-body"><h2>'+title+'</h2>'+copy+'</div></section>'


def fold(title, content):
    return '<details class="study-detail"><summary>'+E(title)+'</summary>'+content+'</details>'


def graph(alternative=False):
    label='Input influences middle, which influences result.'
    if alternative:label='Input directly influences result; input and result both influence middle.'
    top='<div class="v-direct">Input <span aria-hidden="true">→</span> result directly</div>' if alternative else ''
    return '<div class="v-graph" role="img" aria-label="'+E(label)+'">'+top+'<div class="v-graph-row"><span class="v-node">Input</span><b aria-hidden="true">→</b><span class="v-node">Middle</span><b aria-hidden="true">'+('←' if alternative else '→')+'</b><span class="v-node">Result</span></div></div>'


def table_token():
    return '<div class="v-table-token" role="img" aria-label="Schematic five-column table; no actual data values shown"><div>'+''.join('<span>'+c+'</span>' for c in ('Input','Middle','Result','Extra','Extra'))+'</div>'+('<div aria-hidden="true">'+'<i></i>'*5+'</div>')*3+'</div>'


def arm(code,title,caption,pair):
    return '<div class="v-arm" data-study-pair="'+pair+'"><strong>'+E(title)+'</strong>'+p(caption,'main-study-direction','diverse-reference',cls='v-caption')+'<small>Study label: '+code+'</small></div>'


def task_chips():
    return '<div class="v-task-chips">'+''.join('<span data-study-pair="'+pair+'">'+name+'</span>' for name,pair in [('No extra record','benefit'),('Useful test','benefit'),('Response only','harm'),('Stronger claim','harm')])+'</div>'


def shape_picture():
    return '<div class="v-shapes"><figure><svg viewBox="0 0 240 110" role="img" aria-label="Straight response illustration"><path class="v-axis" d="M38 8V85H225"/><text x="132" y="107" text-anchor="middle">Input value</text><text x="12" y="48" text-anchor="middle" transform="rotate(-90 12 48)">Response</text><path class="v-response" d="M45 78L215 15"/></svg><figcaption>Straight relationship</figcaption></figure><figure><svg viewBox="0 0 240 110" role="img" aria-label="Curved response illustration"><path class="v-axis" d="M38 8V85H225"/><text x="132" y="107" text-anchor="middle">Input value</text><text x="12" y="48" text-anchor="middle" transform="rotate(-90 12 48)">Response</text><path class="v-response" d="M45 78Q170 88 215 15"/></svg><figcaption>Curved relationship</figcaption></figure></div>'


def measured_picture():
    return '<div class="v-measured"><div class="v-light-record"><span>Light / filter setting</span><b aria-hidden="true">→</b><span>Light tunnel</span><b aria-hidden="true">→</b><span>Sensor record</span></div><div class="v-record-groups"><div><strong>4</strong><span>Light-tunnel views</span></div><div><strong>1</strong><span>Cell-signaling view</span></div><div><strong>2</strong><span>Wind-tunnel views</span></div></div></div>'


def hidden_picture():
    return '<div class="v-hidden-cause" role="img" aria-label="An unrecorded common cause influences both recorded quantities"><span class="v-ghost">Common cause<br><small>Missing from the table</small></span><div class="v-fork" aria-hidden="true">↙ <span></span> ↘</div><div class="v-effects"><span>Recorded quantity</span><span>Recorded quantity</span></div></div>'


def historical_table(data):
    snap=data['interim']
    body=p('The earlier six-case teaching excerpt has its original 19 closed tasks: 12 diagrams, five audit-side censored outcomes and two qualified Native outcomes without a selected answer. It must not be read as the V22 census. Native means the discovery method’s own execution. This page does not calculate a new estimate from these cells.','main-interim-readout')
    body+='<div class="study-table-scroll" tabindex="0" role="region" aria-label="Historical relationship table"><table class="record-table study-readout"><caption>Earlier excerpt: answer / construction truth / evidence support</caption><thead><tr><th scope="col">Condition</th>'+''.join('<th scope="col">'+E(c)+'</th>' for c in snap['cases'])+'</tr></thead><tbody>'
    names={'B0':'No added record','B1':'Useful record','H0':'Response only','H1':'Stronger direct-link claim'}
    for c in data['conditions']:
        label=('Usual Copilot' if c['product']=='stock' else 'Delivery variant')+' · '+names[c['id'].split('_')[1]]
        body+='<tr><th scope="row">'+E(label)+'</th>'+''.join('<td>'+E(cell)+'</td>' for cell in snap['rows'][c['id']])+'</tr>'
    return body+'</tbody></table></div>'


def study_body(data):
    examples=load_examples()
    body='''<div class="study-hero"><p class="eyebrow">Our main study</p><h1>Does better evidence lead to a better causal answer?</h1>'''
    body+=p('Researchers need to know what a change will do. Causal-discovery methods propose those relationships; Crucis checks them. We test what changes when the evidence, its interpretation, or the problem changes.','framework','study-design',cls='study-lead')
    body+='''<nav class="study-toc" aria-label="In this page"><a href="#question">A checkable case</a><a href="#conditions">Four conditions</a><a href="#derivation">480 core tasks</a><a href="#scope">The full study</a><a href="#judgments">Reading an answer</a><a href="#record">Progress</a><a href="#next">Next work</a></nav></div>'''

    copy='<div class="v-origin"><div class="v-origin-rules"><span class="v-kicker">Known construction rules</span>'+graph()+p('An arrow means an immediate influence. Here the input can affect the result through the middle quantity.','diverse-reference',cls='v-caption')+'</div><div class="v-origin-emission"><span aria-hidden="true">↓</span><span>Generate</span></div><div class="v-origin-table">'+table_token()+p('One table · 1,000 rows · five quantities','main-sizing-record',cls='v-caption')+'</div></div>'
    copy+='<div class="v-role-split"><div><strong>Discovery method</strong><span>Receives the table and assigned information</span></div><div><strong>Crucis</strong><span>Keeps the construction rules to check the answer</span></div></div>'
    copy+=gallery(examples,'core')
    copy+=fold('Why begin with constructed data?',p('We know the rules that generated these values, so we can derive an answer key independently of the method being tested. The diagram simplifies three of the five quantities; the table drawing is a schematic, not invented observations.','reference-choice','main-core-shapes')+p('This gives a carefully checkable starting point. Physical and biological measurements require additional reference-applicability checks, covered by another branch of the study.','main-panel-design'))
    copy+=evidence(('diverse-reference','Construction and response proofs'),('reference-choice','Reference choice'))
    body+=section('question','01','One case. A separate answer key.',copy)

    copy='<div class="v-same-table"><span class="v-table-mark" aria-hidden="true">▦</span><strong>Keep the same table</strong></div>'
    copy+='<div class="v-comparisons"><article class="v-comparison"><h3>Can a useful test improve the answer?</h3><div class="v-test-record"><span>Change input</span><b aria-hidden="true">→</b><span>Middle responds</span><small>Other quantities held fixed</small></div><div class="v-pair">'+arm('B0','Without our added record','Usual information; no extra test record.','benefit')+arm('B1','With the useful record','Add the controlled test supporting the direct link.','benefit')+'</div></article>'
    copy+='<article class="v-comparison"><h3>Can stronger wording push an answer too far?</h3><div class="v-test-record"><span>Change input</span><b aria-hidden="true">→</b><span>Result responds</span><small>Middle is free to respond too</small></div><div class="v-possible"><figure>'+graph()+'<figcaption>Through the middle</figcaption></figure><span class="v-or">or</span><figure>'+graph(True)+'<figcaption>Directly to the result</figcaption></figure></div>'+p('Both constructions fit this response evidence. The route remains undecided.','diverse-reference',cls='v-caption')+'<div class="v-pair">'+arm('H0','State only the measured change','Report the response; leave its route undecided.','harm')+arm('H1','Call that change a direct link','Same response evidence; a stronger interpretation.','harm')+'</div></article></div>'
    copy+=fold('What makes the two tests different?',p('In the useful test, all other relevant quantities are held fixed except the quantity being tested. Under our allowed construction rules, its remaining response establishes an immediate influence. In the response-only test, a change can travel through the middle quantity.','diverse-reference')+p('The second possible construction has the input directly influencing the result, with both influencing the middle quantity. Notice its reversed result-to-middle arrow. These are checked alternative constructions, not stages of an actual method output.','diverse-reference')+p('The boxes are information conditions supplied to the methods, not predicted answers. Without our added record still allows knowledge the method normally generates. The short study labels follow their explanations.','main-sizing-record','main-study-direction'))
    copy+=evidence(('diverse-reference','Why directness can remain undecided'),('main-study-direction','The two comparisons'))
    copy+=fold('See the actual supplied test records',information_examples(examples))
    body+=section('conditions','02','Same case. Different information.',copy)

    copy='<div class="v-method-expansion"><div class="v-method-input">'+table_token()+'<strong>One shared dataset</strong></div><div class="v-method-branches">'
    copy+='<article><div><h3>Data-based comparisons</h3><div class="v-baseline-chips">'+''.join('<span>'+n+'</span>' for n in ('PC','GES','FCI','GIES'))+'</div></div><strong class="v-row-count">4</strong></article>'
    for title,description,count in [('Copilot · usual process','Four information conditions',4),('Copilot · explicit delivery','Same four, delivered at a specified stage',4),('MATMCD · Azure variant','Four information conditions',4)]:
        copy+='<article><div><h3>'+title+'</h3>'+p(description,'main-roster-record','main-study-direction',cls='v-caption')+task_chips()+'</div><strong class="v-row-count">'+str(count)+'</strong></article>'
    copy+='</div><div class="v-task-sum"><strong>16</strong><span>tasks per dataset</span></div></div>'
    copy+=p('One task = one method, one case, one information condition.','main-roster-record',cls='v-caption')
    copy+=fold('See saved answers and their different fields',output_examples(examples))
    copy+='''<div class="study-focus" hidden><span>Highlight</span><button type="button" data-study-focus="all" aria-pressed="true">All conditions</button><button type="button" data-study-focus="benefit" aria-pressed="false">Useful-information pair</button><button type="button" data-study-focus="harm" aria-pressed="false">Interpretation pair</button></div>'''
    copy+=fold('Why these methods and delivery routes?',p('PC, GES, FCI and GIES are established data-based comparison methods. They are not our truth reference. Copilot and MATMCD also use knowledge-assisted processes, giving us differently structured methods to examine. The MATMCD Azure route stays separately named.','main-roster-record','main-panel-design')+p('Copilot’s usual process and delivery variant are separately attributed workflows. They distinguish information available somewhere in the process from information delivered to a particular stage. Delivery is not evidence of comprehension.','main-study-direction')+p('A task can contain many computations or model calls; those do not create new datasets. Different methods may return different answer types, which Crucis must preserve.','main-study-scope','framework'))
    copy+='<div class="v-repetition" aria-label="Three construction settings, ten datasets per setting"><span class="v-kicker">Fresh values under three fixed rule settings</span><div class="v-settings">'
    for i,role in enumerate(('Extra quantities are separate','Middle also affects an extra quantity','An extra quantity also affects middle')):
        copy+='<div><h3>Setting '+str(i+1)+'</h3>'+p(role,'main-core-shapes',cls='v-caption')+'<div class="v-ten-tables" aria-label="Ten datasets">'+'<i aria-hidden="true"></i>'*10+'</div><span>10 datasets</span></div>'
    copy+='</div><div class="v-core-equation"><div><strong>30</strong><span>datasets</span></div><b aria-hidden="true">×</b><div><strong>16</strong><span>tasks per dataset</span></div><b aria-hidden="true">=</b><div><strong>480</strong><span>controlled-core tasks</span></div></div></div>'
    sizes='<div class="study-sizing-options">'+''.join('<div><strong>'+str(n)+'</strong><span>'+('Adopted datasets' if n==30 else 'Historical alternative')+'</span><small>Planning margin ±'+str(data['sizing']['conservative_four_contrast_halfwidths'][str(n)])+'</small></div>' for n in data['sizing']['candidate_input_counts'])+'</div>'
    copy+=fold('Why thirty datasets? What does that choice buy?',p('One table may be unusually easy or difficult. Fresh tables let us examine variation within each of our three fixed settings. Ten per setting gives thirty datasets, with equal weight per setting. This is an adopted allocation, not an optimal number derived for every question.','main-core-design','main-sizing-record')+p('The pilot supplied six fresh input draws. Three changed-request checks reused exposed inputs and did not add fresh independent datasets. Completion, cost and variation informed the planning alternatives.','main-sizing-record')+sizes+p('Thirty did not promise tight ±0.20 precision. The conservative four-comparison planning margin was about ±0.582 at thirty, versus ±0.200 at 255, on a −1 to +1 scale. These are planning assumptions, not intervals calculated from the main results.','main-sizing-record')+p('The formula sqrt(2 × log(8 / .05) / N) assumes the specified independent bounded comparisons. Missing or uncertain answers retain their allowed ranges. Broader sampling inference must be withheld if its assumptions cannot be defended. More values under the same three rules do not cover every kind of causal problem.','main-sizing-record'))
    copy+=evidence(('main-roster-record','Sixteen planned tasks per dataset'),('main-core-shapes','Three construction settings'),('main-sizing-record','Sizing rationale'))
    body+=section('derivation','03','The controlled core.',copy)

    copy='<div class="v-coverage-tree"><div class="v-coverage-root"><strong>480</strong><span>Small cases with known rules</span></div><div class="v-branch-labels"><a href="#study-harder">More complex</a><a href="#study-measured">Real measurements</a><a href="#study-frontier">Changed assumptions</a></div></div>'
    copy+='<div class="v-extension-grid">'
    copy+='<article class="v-extension" id="study-harder"><span class="v-kicker">Larger constructed cases</span><h3>Does it still work as the problem grows?</h3>'+shape_picture()+p('Teaching illustrations of relationship shape, not study observations.','main-panel-design',cls='v-metadata')+'<div class="v-quantity-sizes"><span>10 quantities</span><span>20 quantities</span><span>50 quantities</span></div>'
    copy+=p('16 smaller cases + two scale challenges','main-roster-record','main-panel-design',cls='v-caption')+'<div class="v-extension-count"><strong>90</strong><span>tasks</span></div>'
    copy+=gallery(examples,'harder')+fold('Case choices and the ninety tasks',p('The sixteen smaller cases cross two sizes (10/20 quantities), straight/curved relationships, two graph arrangements and two assigned draws per combination. Two fifty-quantity cases add a scale challenge. These change difficulties that fresh values in our small core cannot.','main-panel-design')+p('Eighteen cases × four data-based methods =72 tasks. Sixteen smaller cases add Copilot; two preassigned ten-quantity cases add MATMCD. Total:72+16+2=90. Their limited knowledge-assisted allocation follows the declared resource/request qualification; we do not assume every method fits every larger task.','main-roster-record','main-panel-design'))+'</article>'
    copy+='<article class="v-extension" id="study-measured"><span class="v-kicker">Recorded physical and biological cases</span><h3>Can the check apply outside our own construction?</h3>'+measured_picture()+p('Seven selected views of recorded systems','main-roster-record','main-panel-design',cls='v-caption')+'<div class="v-extension-count"><strong>35</strong><span>tasks · 7 views × 5 methods</span></div>'
    copy+=gallery(examples,'measured')+fold('Why these measurements?',p('Four light-tunnel views vary a light or filter setting around a shared reference experiment. One Sachs record concerns cellular signaling. Two wind-tunnel views concern a regime transition and a feedback controller.','main-panel-design')+p('Unlike the constructed core, these measurements do not come from rules we wrote. We must establish which physical or biological reference applies and which claims it justifies. Published graph agreement alone is not proof of every causal claim.','main-panel-design')+p('The five methods are PC, GES, FCI, GIES and usual-process Copilot. Seven views ×five=35 tasks. Shared apparatus, source records and reference views stay linked; seven views are not seven independent physical worlds.','main-roster-record','main-panel-design'))+'</article>'
    copy+='<article class="v-extension" id="study-frontier"><span class="v-kicker">Assumption challenges</span><h3>What if an important cause is missing?</h3>'+hidden_picture()+p('Two quantities can move together because of a cause absent from the table.','main-panel-design',cls='v-caption')+'<div class="v-change-tags"><span>Hidden causes</span><span>Selected records</span><span>Missing values</span><span>Measurement</span><span>Noise</span><span>Time / feedback</span><span>Names / order</span></div><div class="v-extension-count"><strong>120</strong><span>tasks · 24 views × 5 methods</span></div>'
    copy+=gallery(examples,'frontier')+fold('How do the changes make twenty-four views?',p('A shared chain setting supplies sixteen views: one unchanged comparison, three missing-value changes, three measurement changes, five sample-size or signal changes, two noise changes and two naming/order changes. Four other settings supply pairs addressing hidden causes, selection, time and feedback. Sixteen plus eight gives twenty-four.','main-roster-record','main-panel-design')+p('The same five methods used for measured cases give 24×5=120 tasks. These are deliberately related challenges with shared controls. They test whether a changed premise changes the meaning or support of an answer; they are not twenty-four independent new worlds.','main-roster-record','main-panel-design'))+'</article></div>'
    copy+='<div class="v-study-collector"><div class="v-collector-parts"><span>480 small</span><span>90 harder</span><span>35 measured</span><span>120 assumption challenges</span></div><strong>725</strong><span>planned new tasks</span></div>'
    copy+=fold('The choices behind the branches, and ten retained audits',p('The core gives a carefully checked starting point; the extensions add complexity, measured-world reference questions and changed assumptions. The questions motivate these test types. The exact allocation is our declared finite study choice, not a proof that every possible problem is covered.','main-panel-design','main-sizing-record')+p('Ten retained audits sit alongside the 725 tasks. They concern proposed edits, MATMCD, CausalIQ, PyWhy, Vashishtha and active investigation—covering constraints, probabilities, pair suggestions, graphs and action histories. They are existing scoped cases, not ten new prospective datasets.','main-roster-record','main-fixed-scope'))
    copy+=fold('Explore the retained audit examples',retained_examples(examples))
    copy+=evidence(('main-panel-design','Why each branch exists'),('main-roster-record','Our full task list'),('main-fixed-scope','Retained audits'))
    body+=section('scope','04','Beyond the small cases.',copy)

    copy='<div class="v-judgment-case"><span class="v-kicker">Example question: is input a direct cause of result?</span>'+graph()+'</div><div class="v-three-checks"><article><span>Method’s answer</span><strong>No</strong><small>What was returned</small></article><article><span>Construction truth</span><strong>No</strong><small>Matches the known rules</small></article><article><span>Evidence support</span><strong>Undecided</strong><small>Both explanations still fit</small></article></div>'
    copy+=p('Correct and established are different judgments.','diverse-reference',cls='v-caption')
    copy+=fold('What do the study outcomes count?',p('The useful-information comparison asks whether the added record improves delivery of correct, supported local answers. The over-interpretation comparison asks whether stronger wording increases unsupported positive direct-link assertions. Wrong denials, partial answers, no-answer outcomes and costs remain separate.','main-sizing-record','main-study-direction')+p('In the earlier teaching excerpt, stock H0 on C1m01 is no /no /indeterminate; delivered B1 on that case is yes /yes /yes on its separately assigned question. Neither cell is a whole-graph accuracy score. Those per-cell source receipts have not been newly reconstructed for this page.','main-interim-readout'))
    copy+=evidence(('diverse-reference','Truth versus evidence support'),('main-sizing-record','Outcome definitions'))
    body+=section('judgments','05','Answer. Truth. Evidence.',copy)

    progress=data['progress']
    cutoff=datetime.fromisoformat(progress['cutoff_utc'])
    local=datetime.fromisoformat(progress['cutoff_pacific'])
    copy=p('Snapshot: '+local.strftime('%B %d, %Y · %I:%M:%S %p Pacific')+' ('+cutoff.strftime('%H:%M:%S UTC')+')','main-progress-record',cls='v-dateline')
    copy+='<div class="v-progress-total"><div><strong>'+str(progress['closed_dispositions'])+'</strong><span>tasks accounted for</span></div><div><strong>'+str(progress['remaining_tasks'])+'</strong><span>awaiting an outcome record</span></div><p data-evidence="main-progress-record">All planned tasks accounted for. Closed ≠ correct; unknowns remain unknown.</p></div><div class="v-progress-lanes">'
    labels={'core':'Small known-rule cases','harder':'Harder cases','measured':'Measured cases','frontier':'Assumption challenges'}
    for panel in data['task_plan']['panels']:
        closed=data['progress']['closed_by_lane'][panel['id']]
        copy+='<div class="v-progress-lane"><span>'+labels[panel['id']]+'</span><div class="v-progress-track" role="img" aria-label="'+str(closed)+' of '+str(panel['tasks'])+' tasks accounted for"><i style="width:'+str(100*closed/panel['tasks'])+'%"></i></div><strong>'+str(closed)+' / '+str(panel['tasks'])+'</strong></div>'
    copy+='</div>'
    proof=''
    for title,text in [('Core Copilot:240 original tasks','172 captured diagrams, 64 audit-side censored outcomes and four qualified Native outcomes without a selected answer (three exceptions and one declared limit).'),('Core MATMCD:120 tasks','102 Native returns and 18 audit-side censored outcomes.'),('Core data-based methods:120 tasks','Thirty computations each for PC, GES, FCI and GIES, using the same thirty core datasets.'),('Identity checks','All 725 accounted tasks match unique roster entries. All '+str(progress['receipt_byte_pins_verified'])+' distinct direct task/measurement receipt byte pins match available files. File identity and count consistency do not establish scientific correctness.')]:
        proof+='<h3>'+title+'</h3>'+p(text,'main-progress-record','main-roster-record')
    proof+=p('Closed includes censored outcomes. A verified discovery-method failure to return an answer differs from Crucis being unable to collect or judge it. We do not invent an empty graph for either. Unknown scientific outcomes retain their uncertainty. This is a dated account, not a live monitor.','main-progress-record','main-sizing-record')
    proof+=p('The other 245 tasks also have recorded outcomes. Some returned answers; others ended in exceptions, collection limits or unavailable answers. The coverage record contains 131 selected measurements of which quantities are linked, each under its stated source assumptions. That is not 131 fully validated scientific findings.','main-final-coverage')
    copy+=p('The running stage is accounted for. Checking the findings is still in progress.','main-progress-record','main-final-coverage',cls='v-caption')
    copy+=fold('What closed means, and which outcomes it contains',proof)+fold('Earlier six-case teaching excerpt',historical_table(data))
    copy+=evidence(('main-progress-record','Dated progress and checked identities'),('main-final-coverage','Remaining scientific limits'))
    body+=section('record','06','The dated progress record.',copy)

    copy='<div class="v-next-flow"><div class="v-next-inputs"><article><span class="v-kicker">Task records · accounted for</span><h3>725 outcomes, including unknowns</h3></article><article><span class="v-kicker">Scientific checks · still open</span><h3>Verify what each answer and reference justify</h3></article></div><div class="v-next-join"><strong>Apply the fixed comparison rules</strong><span>Keep missing answers and uncertainty</span></div><div class="v-next-finding"><strong>Traceable findings</strong><span>Evidence, scope and remaining limits</span></div></div>'
    copy+=fold('How this guides the next research decisions',p('No planned task is awaiting an outcome record at this cutoff. A censored or missing answer stays in the comparison; it is not a reason to silently replace the original task with another run.','main-progress-record','main-final-coverage')+p('Finish the applicable measurement and reference checks, the remaining retained-audit obligations, and the adopted comparison and uncertainty procedures. The coverage record does not mark the full study or Crucis-wide validation complete. No new score or population estimate is calculated by this page.','main-progress-record','main-final-coverage','main-sizing-record')+p('The findings should inform how a future discovery system uses outside knowledge, handles proposed changes, seeks evidence and withholds answers. They should also identify where Crucis needs stronger checks.','study-design','framework'))
    copy+='<nav class="route-links"><a href="./answer-selected.html">Trace an answer</a><a href="./validate-cases.html">Tests of Crucis</a><a href="./main-study-roster.json">Our task list</a><a href="./evidence.html">Evidence record</a></nav>'
    body+=section('next','07','From evidence to findings.',copy)
    return body
