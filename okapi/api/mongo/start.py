from okapi.api.mongo.server import run_server
from okapi.interfaces.storage import db
from okapi.utilities import log
from okapi.utilities.config import Config
from okapi.utilities.functions import init_lexer_parsers


def start(verbose=False):
    logger = log.getLogger(__name__)
    logger.info("Mongo API is starting..")
    config = Config()
    db.init()
    init_lexer_parsers()

    run_server(config)
