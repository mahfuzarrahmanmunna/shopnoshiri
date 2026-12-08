from . import models


def post_init(env):
    env['shopnoshiri.setup']._apply()
