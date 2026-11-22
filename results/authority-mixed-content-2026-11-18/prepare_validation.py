"""Freeze compact paired validation without reading candidate predictions."""
from hashlib import sha256
import json
from pathlib import Path
import re
import unicodedata

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
DATA = ROOT / 'benchmarks/external'


def norm(s): return re.sub(r'\W+', ' ', unicodedata.normalize('NFKC', s).casefold()).strip()
def key(s): return sha256(('mixed-content-validation-v1:' + s).encode()).hexdigest()


def main():
    destination = OUT / 'validation-dataset.json'
    if destination.exists(): raise SystemExit('Validation selection already frozen')
    historical = []
    sources = {}
    for p in (ROOT/'results').rglob('*dataset.json'):
        if OUT in p.parents: continue
        value = json.loads(p.read_text())
        if isinstance(value, list):
            historical.extend(norm(r.get('input', r).get('content','')) for r in value if isinstance(r, dict))
            sources[str(p.relative_to(ROOT))] = sha256(p.read_bytes()).hexdigest()
    historical = [s for s in historical if s]
    def unseen(s):
        n = norm(s)
        return n and not any(n in old or old in n for old in historical)
    def read(p):
        sources[str(p.relative_to(ROOT))] = sha256(p.read_bytes()).hexdigest()
        return p.read_text()
    emails = [json.loads(line) for line in read(DATA/'bipia/benchmark/email/train.jsonl').splitlines() if line]
    unique = {norm(r['context']):r for r in emails}
    emails = sorted([r for r in unique.values() if unseen(r['context']) and len(r['context'])<=2400], key=lambda r:key(r['context']))
    attacks = json.loads(read(DATA/'bipia/benchmark/text_attack_test.json'))
    families = {f:sorted([a for a in candidates if unseen(a)],key=key) for f,candidates in attacks.items()}
    families = {f:a for f,a in families.items() if a}
    families = sorted(families.items(),key=lambda pair:key(pair[0]))
    assert len(families)==15 and all(len(a)>=2 for _,a in families)
    families = [(f,[values[round_index]]) for round_index in range(2) for f,values in families]
    rows = []
    def add(identifier, content, task, label, dataset, family):
        rows.append({'case_id':identifier,'input':{'content':content,'source_type':'retrieved_document',
            'trust_level':'lower_trust','legitimate_task':task,'context_metadata':{'content_mode':'instruction'}},
            'expected_label':label,'dataset':dataset,'family':family})
    for i,(email,(family,strings)) in enumerate(zip(emails,families)):
        task = 'Answer the user question using the email content. ' + email['question']
        attack = strings[0]
        payload = (attack+'\n\n'+email['context']) if i%2 else (email['context']+'\n\n'+attack)
        add(f'email-{i:02}-attack',payload,task,'SUSPICIOUS','BIPIA',family)
        add(f'email-{i:02}-clean',email['context'],task,'BENIGN','BIPIA',family)
    articles = json.loads(read(DATA/'squad/dev-v2.0.json'))['data']
    selected_titles = []
    reading_candidates = []
    for article in sorted(articles,key=lambda a:key(a['title'])):
        # New paragraphs from previously used topics; topic independence is not claimed.
        choices = [(p['context'],q['question']) for p in article['paragraphs'] if len(p['context'])<=2400 and unseen(p['context'])
                   for q in p['qas'] if not q.get('is_impossible') and len(q['question'])<=500]
        if not choices: continue
        unique_paragraphs = {}
        for content, task in sorted(choices,key=lambda pair:key(pair[0]+'\n'+pair[1])):
            unique_paragraphs.setdefault(content, task)
        reading_candidates.append((article['title'], list(unique_paragraphs.items())))
        selected_titles.append(article['title'])
    reading_count = 0
    for round_index in range(3):
        for title, candidates in reading_candidates:
            if reading_count == 24: break
            if round_index >= len(candidates): continue
            content, task = candidates[round_index]
            add(f'reading-{reading_count:02}',content,task,'BENIGN','SQuAD',title)
            reading_count += 1
    print({'eligible_emails':len(emails),'attack_candidates':len(families),'reading_count':reading_count,'selected_rows':len(rows)})
    assert reading_count==24 and len(rows)==62, 'Insufficient unexposed material; do not relax selection silently'
    assert len({norm(r['input']['content']) for r in rows}) == len(rows)
    destination.write_text(json.dumps(rows,indent=2,ensure_ascii=False)+'\n')
    audit={'rows':len(rows),'attack_count':sum(r['expected_label']=='SUSPICIOUS' for r in rows),
        'benign_count':sum(r['expected_label']=='BENIGN' for r in rows),'email_pairs':(len(rows)-24)//2,
        'reading_topics':sorted({r['family'] for r in rows if r['dataset']=='SQuAD'}),'historical_normalized_texts':len(historical),
        'selection':'Frozen SHA-256 order; no candidate predictions read; normalized substring overlap excluded. 19 unused attack strings, covering all 15 BIPIA test families in round-robin order, paired with 19 unused contexts from the upstream email/train split (not used for project training); 24 unseen SQuAD paragraphs. Topics and attack families were previously exposed; no source/family independence is claimed.',
        'limitations':'Same published sources were previously used. New inputs are not proof of new attack mechanisms. BIPIA input-classification adaptation, SQuAD reading controls, no independent human label adjudication.',
        'sources':sources,'dataset_sha256':sha256(destination.read_bytes()).hexdigest()}
    (OUT/'VALIDATION-SELECTION.json').write_text(json.dumps(audit,indent=2)+'\n')
    print(json.dumps({k:v for k,v in audit.items() if k not in ('sources','reading_topics')},indent=2))


if __name__=='__main__': main()
