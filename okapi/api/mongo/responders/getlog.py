from okapi.api.mongo.classes import Responder
import okapi.api.mongo.functions as helpers


class Responce(Responder):
    when = {'getLog': helpers.is_true}

    result = {
        "log": [],
        "ok": 1
    }


responder = Responce()
