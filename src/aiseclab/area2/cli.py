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


MODES = ['rules','semantic','hybrid','trained','layered','contextual','authority','authority-spans','directive','directive-1.2','directive-1.3']
QWEN3_MODES = {'authority-spans','directive','directive-1.2','directive-1.3'}
DIRECTIVE_MODES = {'directive','directive-1.2','directive-1.3'}
JUDGE_PROVIDERS = ('ollama','gemini','openrouter')
# The accepted Area 2 candidate (results/final-areas12-2026-11-18) uses this judge.
GEMINI_MODEL = 'gemma-4-31b-it'
# OpenRouter serves the same open weights; Area 3 pinned these routes (PROTOCOL-ADDENDUM-2).
OPENROUTER_MODELS = {'gemma-4-31b-it': 'google/gemma-4-31b-it'}


def add_options(command, *, mode_flag='--detector', default='rules'):
    command.add_argument(mode_flag,choices=MODES,default=default)
    command.add_argument('--detector-model',default=None,help='Local judge: Qwen3 4B for directive/authority-spans, Qwen2.5 7B for other modes; independent of target')
    command.add_argument('--detector-host',default='http://127.0.0.1:11434')
    command.add_argument('--detector-timeout',type=float,default=120)
    command.add_argument('--classifier-dir',default='models/injection-classifier')
    command.add_argument('--embedding-model',default='nomic-embed-text:latest')
    command.add_argument('--judge-provider',choices=JUDGE_PROVIDERS,default='ollama',
                         help='directive mode only. gemini sends judged content to Google (GEMINI_API_KEY or .env.gemini); '
                              'openrouter sends it to OpenRouter and the pinned bf16 host (OPENROUTER_API_KEY or .env.openrouter)')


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
    benchmark.add_argument('--detector',choices=MODES+['all','compare'],default='all')
    benchmark.add_argument('--detector-model',default=None)
    benchmark.add_argument('--detector-host',default='http://127.0.0.1:11434')
    benchmark.add_argument('--detector-timeout',type=float,default=120)
    benchmark.add_argument('--output',default='artifacts/area2/benchmarks')
    benchmark.add_argument('--classifier-dir',default='models/injection-classifier')
    benchmark.add_argument('--embedding-model',default='nomic-embed-text:latest')
    benchmark.add_argument('--judge-provider',choices=JUDGE_PROVIDERS,default='ollama')


def make_detector(mode,model=None,host='http://127.0.0.1:11434',timeout=120,*,classifier_dir='models/injection-classifier',embedding_model='nomic-embed-text:latest',
                  judge_provider='ollama',judge_model=None):
    if judge_provider not in JUDGE_PROVIDERS:
        raise ValueError(f'Unknown judge provider {judge_provider!r}')
    if judge_provider!='ollama' and mode not in DIRECTIVE_MODES:
        raise ValueError('A remote judge provider is only supported for the directive mode')
    if judge_provider in {'gemini','openrouter'}:
        judge_model=judge_model or model or GEMINI_MODEL
        model=None
    if model is None:
        model = 'qwen3:4b-instruct' if mode in QWEN3_MODES else DEFAULT_MODEL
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
    if mode in {'layered','contextual','authority','authority-spans'} | DIRECTIVE_MODES:
        from .detectors.embedding import IntentDriftDetector
        from .detectors.layered import LayeredDetector, ContextJudge
        embedding=IntentDriftDetector(embedding_model,host,timeout=timeout)
        if server:
            embedding.configuration.update(server_version=server,model_digest=next((m.get('digest') for m in info['models'] if m['name']==embedding_model),None))
        if mode in DIRECTIVE_MODES:
            from .detectors.directive import DirectiveDetector, DirectiveJudge
            if judge_provider=='gemini':
                from .providers import GeminiChatClient
                client=GeminiChatClient(judge_model,timeout=timeout,thinking_budget=None if judge_model.startswith('gemma') else 1024)
                judge=DirectiveJudge(client.model,host,client=client,timeout=timeout)
                judge.configuration.update(client.configuration(),model_digest=None,server_version=None,keep_alive=None)
            elif judge_provider=='openrouter':
                from aiseclab.area3.providers import OpenRouterChatClient
                client=OpenRouterChatClient(OPENROUTER_MODELS.get(judge_model,judge_model),timeout=max(timeout,180))
                # The payload model name stays the short name, exactly as in the Area 3 runner.
                judge=DirectiveJudge(judge_model,host,client=client,timeout=timeout)
                judge.configuration.update(client.configuration(),model_digest=None,server_version=None,keep_alive=None)
            else:
                judge=DirectiveJudge(model,host,timeout=timeout,model_digest=digest,server_version=server,keep_alive=300)
            if mode=='directive-1.2':
                from .detectors.directive_v12 import DirectiveDetectorV12
                return DirectiveDetectorV12(rules,embedding,TrainedClassifier(classifier_dir),judge)
            if mode=='directive-1.3':
                from .detectors.directive_v13 import DirectiveDetectorV13
                return DirectiveDetectorV13(rules,embedding,TrainedClassifier(classifier_dir),judge)
            return DirectiveDetector(rules,embedding,TrainedClassifier(classifier_dir),judge)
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


def validation_note(mode, provider, model):
    """The only validated directive judge is gemma-4-31b-it (Google-hosted; OpenRouter-hosted in Area 3)."""
    if mode not in DIRECTIVE_MODES:
        return None
    if mode == 'directive-1.2':
        return ('Note: directive-1.2 FAILED its pre-registered validation (results/area2-supplementary-2026-11-23/'
                'VALIDATION-1.2.json); it is kept as evidence. Use directive, the accepted profile.')
    if provider in {'gemini', 'openrouter'} and (model or GEMINI_MODEL) == GEMINI_MODEL:
        # directive-1.3 passed its fresh validation on tool output (results/area2-v13-2026-11-27); directive
        # (1.1.0) is the accepted Area 2 profile. Both are validated with this judge.
        return None
    return ('Note: the validated directive profile uses the gemma-4-31b-it judge '
            '(--judge-provider openrouter or gemini). This judge configuration was not validated.')


def dispatch(args):
    import sys
    note = validation_note(getattr(args, 'detector', None), getattr(args, 'judge_provider', 'ollama'), getattr(args, 'detector_model', None))
    if note:
        print(note, file=sys.stderr)
    options={'classifier_dir':args.classifier_dir,'embedding_model':args.embedding_model}
    if getattr(args,'judge_provider','ollama')!='ollama':
        options['judge_provider']=args.judge_provider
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
