from core.brain import Brain

_brain: Brain | None = None


def get_brain() -> Brain:
    global _brain
    if _brain is None:
        _brain = Brain()
    return _brain


def enable_ai() -> bool:
    from core.ai_adapter import AIAdapter, _load_config
    global _brain
    cfg = _load_config()
    adapter = AIAdapter(cfg)
    if not adapter.is_ai_mode:
        return False
    _brain = Brain(ai_adapter=adapter)
    return True


def run(text: str):
    return get_brain().process(text)
