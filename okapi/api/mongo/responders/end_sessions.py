from okapi.api.mongo.classes import Responder
import okapi.api.mongo.functions as helpers


class Responce(Responder):
    when = {'endSessions': helpers.is_true}

    result = {
        'ok': 1
    }


responder = Responce()
