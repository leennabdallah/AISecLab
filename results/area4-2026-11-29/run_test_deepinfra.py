"""Area 4 test with the Area 2/3 Gemma checks routed to OpenRouter's DeepInfra fp8 host (addendum 2).
The firewall code is unchanged and frozen; only the judge host behind the Area 3 context changes."""
from aiseclab.area3 import providers

_init = providers.OpenRouterChatClient.__init__


def pinned(self, model=providers.DEFAULT_MODEL, **kw):
    if model == providers.DEFAULT_MODEL:
        kw.update(providers=('deepinfra',), quantizations=('fp8',))
    _init(self, model, **kw)


providers.OpenRouterChatClient.__init__ = pinned

if __name__ == '__main__':
    import run_area4  # noqa: F401  (sys.path setup)
    import area4_test
    area4_test.run(None)
