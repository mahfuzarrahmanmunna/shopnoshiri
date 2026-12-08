from .catalogue import build_menu, load_bangla, sync


def post_init(env):
    sync(env)
    build_menu(env)
    load_bangla(env)
