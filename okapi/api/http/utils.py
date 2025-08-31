import json
from typing import Optional
from datetime import datetime

from flask import Response


def http_response(status_code: int, title: Optional[str] = None, detail: Optional[str] = None, data = None):
    ''' Wrapper for error responce acoording with RFC 7807 (https://tools.ietf.org/html/rfc7807)

        :param status_code: int - http status code for response
        :param title: str
        :param detail: str
        :param data: object

        :return: flask Response object
    '''
    if title is None:
        if status_code >= 300:
            title = 'Error'
        else:
            title = 'Success'
    if detail is None:
        if status_code < 300:
            detail = "The requested success"
        elif 400 <= status_code < 500:
            detail = "A client error occurred. Please check your request and try again."
        elif 500 <= status_code < 600:
            detail = "A server error occurred. Please try again later."
        else:
            detail = "An error occurred while processing the request. Please try again later."

    return Response(
        response=json.dumps({
            'title': title,
            'detail': detail,
            'data': data,
            'timestamp': str(datetime.now())
        }),
        status=status_code,
        headers={
            'Content-Type': 'application/problem+json'
        }
    )
