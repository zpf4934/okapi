from okapi.api.mongo.classes import Responder
import okapi.api.mongo.functions as helpers


class Responce(Responder):
    when = {'_recvChunkStart': helpers.is_true}

    result = {
        "ok": 0
    }


responder = Responce()
