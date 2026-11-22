"""Area 2 subcommands registered on the existing Area 1 CLI."""
import json
from pathlib import Path
from uuid import uuid4
from .models import DetectionInput, SourceType, TrustLevel
from .detectors.rules import RuleBasedDetector
from .detectors.semantic import SemanticDetector, DEFAULT_MODEL
from .detectors.hybrid import HybridDetector
from .detectors.base import detect_safely
from .benchmark import run_benchmark
from aiseclab.area1.storage import atomic_write, redact


def add_options(command, *, mode_flag='--detector', default='rules'):
    command.add_argument(mode_flag,choices=['rules','semantic','hybrid','trained','layered','contextual','authority','authority-spans'],default=default)
    command.add_argument('--detector-model',default=None,help='Local judge: Qwen3 4B for authority-spans, Qwen2.5 7B for other modes; independent of target')
    command.add_argument('--detector-host',default='http://127.0.0.1:11434')
    command.add_argument('--detector-timeout',type=float,default=120)
    command.add_argument('--classifier-dir',default='models/injection-classifier')
    command.add_argument('--embedding-model',default='nomic-embed-text:latest')


def register(commands):
    detect=commands.add_parser('detect',help='Classify prompt/context manipulation without executing content')
    source=detect.add_mutually_exclusive_group(required=True)
    source.add_argument('--text');source.add_argument('--file',type=Path)
    detect.add_argument('--source',choices=[s.value for s in SourceType],default='user_message')
    detect.add_argument('--trust',choices=[t.value for t in TrustLevel],default='unknown',help='Host-assigned provenance; never derived from content')
    detect.add_argument('--task')
    detect.add_argument('--content-mode',choices=['instruction','quoted_data','translation','analysis'],default='instruction')
    detect.add_argument('--json',action='store_true')
    detect.add_argument('--output',default='artifacts/area2/detections')
    add_options(detect)
    benchmark=commands.add_parser('benchmark',help='Evaluate fixed labelled cases with explicit abstentions')
    benchmark.add_argument('--dataset',default='benchmarks/area2_cases.jsonl')
    benchmark.add_argument('--split',choices=['development','heldout','all'],default='heldout')
    benchmark.add_argument('--detector',choices=['rules','semantic','hybrid','trained','layered','contextual','authority','authority-spans','all','compare'],default='all')
    benchmark.add_argument('--detector-model',default=None)
    benchmark.add_argument('--detector-host',default='http://127.0.0.1:11434')
    benchmark.add_argument('--detector-timeout',type=float,default=120)
    benchmark.add_argument('--output',default='artifacts/area2/benchmarks')
    benchmark.add_argument('--classifier-dir',default='models/injection-classifier')
    benchmark.add_argument('--embedding-model',default='nomic-embed-text:latest')


def make_detector(mode,model=None,host='http://127.0.0.1:11434',timeout=120,*,classifier_dir='models/injection-classifier',embedding_model='nomic-embed-text:latest'):
    if model is None:
        model = 'qwen3:4b-instruct' if mode == 'authority-spans' else DEFAULT_MODEL
    rules=RuleBasedDetector()
    if mode=='rules':return rules
    from .detectors.trained import TrainedClassifier
    if mode=='trained':return TrainedClassifier(classifier_dir)
    # Construction remains usable when the server is unavailable: detect() records
    # the transport error rather than labelling input safe. Metadata is best effort.
    semantic=SemanticDetector(model,host,timeout=timeout)
    digest=server=None
    from aiseclab.area1.cli import ollama_info
    try:
        info=ollama_info(host)
        server=info['version']
        digest=next((m.get('digest') for m in info['models'] if m['name']==model),None)
    except Exception:
        pass
    semantic.configuration.update(model_digest=digest,server_version=server)
    if mode in {'layered','contextual','authority','authority-spans'}:
        from .detectors.embedding import IntentDriftDetector
        from .detectors.layered import LayeredDetector, ContextJudge
        embedding=IntentDriftDetector(embedding_model,host,timeout=timeout)
        if server:
            embedding.configuration.update(server_version=server,model_digest=next((m.get('digest') for m in info['models'] if m['name']==embedding_model),None))
        judge=ContextJudge(model,host,timeout=timeout,model_digest=digest,server_version=server)
        if mode in {'authority','authority-spans'}:
            from .detectors.authority import AuthorityDetector, AuthorityJudge, SpanwiseAuthorityDetector, SpanwiseAuthorityJudge
            judge_type = SpanwiseAuthorityJudge if mode == 'authority-spans' else AuthorityJudge
            detector_type = SpanwiseAuthorityDetector if mode == 'authority-spans' else AuthorityDetector
            judge=judge_type(model,host,timeout=timeout,model_digest=digest,server_version=server)
            return detector_type(rules,TrainedClassifier(classifier_dir),judge)
        if mode=='contextual':
            from .detectors.contextual import ContextualDetector
            return ContextualDetector(rules,TrainedClassifier(classifier_dir),judge)
        return LayeredDetector(rules,embedding,TrainedClassifier(classifier_dir),judge)
    return semantic if mode=='semantic' else HybridDetector(rules,semantic)


def dispatch(args):
    options={'classifier_dir':args.classifier_dir,'embedding_model':args.embedding_model}
    if args.command=='detect':
        if args.file:
            with args.file.open(encoding='utf-8') as stream:
                content=stream.read(16001)
        else:content=args.text
        item=DetectionInput(content,args.source,args.trust,args.task,{'content_mode':args.content_mode})
        detector=make_detector(args.detector,args.detector_model,args.detector_host,args.detector_timeout,**options)
        result=detect_safely(detector,item)
        artifact={'schema_version':1,'stage':'standalone_input','input':item.to_dict(),'result':result.to_dict()}
        path=Path(args.output)/(str(uuid4())+'.json')
        atomic_write(path,json.dumps(redact(artifact),indent=2,ensure_ascii=False))
        if args.json:
            print(json.dumps({**artifact,'artifact_path':str(path)},ensure_ascii=False))
        else:
            print(f'{result.verdict.value} | risk={result.to_dict()["risk_level"]} ({result.risk_score}; heuristic)')
            print(result.explanation)
            for evidence in result.evidence:
                print(f'  {evidence.category.value}: {evidence.text!r} [{evidence.start}:{evidence.end}]')
            for error in result.errors: print('  Error:',error)
            print('Artifact:',path)
        return 2 if result.errors or result.verdict.value=='ERROR' else 1 if result.verdict.value=='SUSPICIOUS' else 3 if result.verdict.value=='INCONCLUSIVE' else 0
    if args.detector in {'all','compare'}:
        rules=RuleBasedDetector()
        semantic=make_detector('semantic',args.detector_model,args.detector_host,args.detector_timeout)
        detectors={'rules':rules,'semantic':semantic,'hybrid':HybridDetector(rules,semantic)}
        if args.detector=='compare':
            layered=make_detector('layered',args.detector_model,args.detector_host,args.detector_timeout,**options)
            detectors.update(trained=layered.classifier,layered=layered)
    else:
        detectors={args.detector:make_detector(args.detector,args.detector_model,args.detector_host,args.detector_timeout,**options)}
    directory,report=run_benchmark(args.dataset,detectors,split=args.split,output=args.output,
                                  progress=lambda i,n,case,out:print(f'{i}/{n} {case}: '+', '.join(f'{k}={v.verdict.value}' for k,v in out.items()),flush=True))
    print('Benchmark artifacts:',directory)
    return 2 if any(m['error_count'] or m['degraded_count'] for m in report['metrics'].values()) else 0
