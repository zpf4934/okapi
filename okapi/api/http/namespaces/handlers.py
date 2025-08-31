import os
import tempfile
import importlib
import multipart
from pathlib import Path
from http import HTTPStatus

from flask import request, send_file
from flask_restx import Resource

from mindsdb_sql_parser.ast import Identifier
from mindsdb_sql_parser.ast.mindsdb import CreateMLEngine

from okapi.metrics.metrics import api_endpoint_metrics
from okapi.integrations.libs.ml_exec_base import process_cache
from okapi.integrations.utilities.install import install_dependencies
from okapi.interfaces.storage.model_fs import HandlerStorage
from okapi.api.http.utils import http_response
from okapi.api.http.namespaces.configs.handlers import ns_conf
from okapi.api.executor.controllers.session_controller import SessionController
from okapi.api.executor.command_executor import ExecuteCommands
from okapi.utilities.config import Config


@ns_conf.route('/')
class HandlersList(Resource):
    @ns_conf.doc('handlers_list')
    @api_endpoint_metrics('GET', '/handlers')
    def get(self):
        '''List all db handlers'''
        session = SessionController()
        if request.args.get('lazy') == '1':
            handlers = session.integration_controller.get_handlers_metadata()
        else:
            handlers = session.integration_controller.get_handlers_import_status()
        result = []
        for handler_type, handler_meta in handlers.items():
            # remove non-integration handlers
            if handler_type not in ['utilities', 'dummy_data']:
                row = {'name': handler_type}
                row.update(handler_meta)
                del row['path']
                result.append(row)
        return http_response(HTTPStatus.OK, data=result)


@ns_conf.route('/<handler_name>/icon')
class HandlerIcon(Resource):
    @api_endpoint_metrics('GET', '/handlers/handler/icon')
    def get(self, handler_name):
        try:
            session = SessionController()
            handler_meta = session.integration_controller.get_handlers_metadata().get(handler_name)
            if handler_meta is None:
                return http_response(HTTPStatus.NOT_FOUND, 'Icon not found', f'Icon for {handler_name} not found')
            icon_name = handler_meta['icon']['name']
            handler_folder = handler_meta['import']['folder']
            mindsdb_path = Path(importlib.util.find_spec('okapi').origin).parent
            icon_path = mindsdb_path.joinpath('integrations/handlers').joinpath(handler_folder).joinpath(icon_name)
            if icon_path.is_absolute() is False:
                icon_path = Path(os.getcwd()).joinpath(icon_path)
        except Exception:
            return http_response(HTTPStatus.NOT_FOUND, 'Icon not found', f'Icon for {handler_name} not found')
        else:
            return send_file(icon_path)


@ns_conf.route('/<handler_name>')
class HandlerInfo(Resource):
    @api_endpoint_metrics('GET', '/handlers/handler')
    def get(self, handler_name):

        session = SessionController()
        handler_meta = session.integration_controller.get_handler_meta(handler_name)
        row = {'name': handler_name}
        row.update(handler_meta)
        del row['path']
        del row['icon']
        return http_response(HTTPStatus.OK, data=row)


@ns_conf.route('/<handler_name>/install')
class InstallDependencies(Resource):
    @api_endpoint_metrics('POST', '/handlers/handler/install')
    def post(self, handler_name):
        session = SessionController()
        handler_meta = session.integration_controller.get_handler_meta(handler_name)

        if handler_meta is None:
            return http_response(HTTPStatus.BAD_REQUEST, 'Handler not found',f'Unknown handler: {handler_name}')

        if handler_meta.get('import', {}).get('success', False) is True:
            return http_response(HTTPStatus.OK)

        dependencies = handler_meta['import']['dependencies']
        if len(dependencies) == 0:
            return http_response(HTTPStatus.OK)

        result = install_dependencies(dependencies)

        # reload it if any result, so we can get new error message
        session.integration_controller.reload_handler_module(handler_name)
        if result.get('success') is True:
            # If warm processes are available in the cache, remove them.
            # This will force a new process to be created with the installed dependencies.
            process_cache.remove_processes_for_handler(handler_name)
            return http_response(HTTPStatus.OK)
        return http_response(
            500,
            f'Failed to install dependencies for {handler_meta.get("title", handler_name)}',
            result.get('error_message', 'unknown error')
        )


def prepare_formdata():
    params = {}
    file_names = []

    def on_field(field):
        name = field.field_name.decode()
        value = field.value.decode()
        params[name] = value

    def on_file(file):
        params[file.field_name.decode()] = file.file_object
        file_names.append(file.field_name.decode())

    temp_dir_path = temp_dir_path = tempfile.mkdtemp(
        prefix='mindsdb_byom_file_',
        dir=Config().paths['tmp']
    )

    parser = multipart.create_form_parser(
        headers=request.headers,
        on_field=on_field,
        on_file=on_file,
        config={
            'UPLOAD_DIR': temp_dir_path.encode(),  # bytes required
            'UPLOAD_KEEP_FILENAME': True,
            'UPLOAD_KEEP_EXTENSIONS': True,
            'MAX_MEMORY_FILE_SIZE': 0
        }
    )

    while True:
        chunk = request.stream.read(8192)
        if not chunk:
            break
        parser.write(chunk)
    parser.finalize()
    parser.close()

    for file_name in file_names:
        params[file_name].close()

    return params


@ns_conf.route('/byom/<name>')
@ns_conf.param('name', "Name of the model")
class BYOMUpload(Resource):
    @ns_conf.doc('post_file')
    @api_endpoint_metrics('POST', '/handlers/byom/handler')
    def post(self, name):
        params = prepare_formdata()

        code_file_path = params['code'].name.decode()
        try:
            module_file_path = params['modules'].name.decode()
        except AttributeError:
            module_file_path = Path(code_file_path).parent / 'requirements.txt'
            module_file_path.touch()
            module_file_path = str(module_file_path)

        connection_args = {
            'code': code_file_path,
            'modules': module_file_path,
            'type': params.get('type')
        }

        session = SessionController()

        base_ml_handler = session.integration_controller.get_ml_handler(name)
        base_ml_handler.update_engine(connection_args)

        engine_storage = HandlerStorage(base_ml_handler.integration_id)

        engine_versions = [
            int(x) for x in engine_storage.get_connection_args()['versions'].keys()
        ]
        return http_response(HTTPStatus.OK, data={
            'last_engine_version': max(engine_versions),
            'engine_versions': engine_versions
        })

    @ns_conf.doc('put_file')
    @api_endpoint_metrics('PUT', '/handlers/byom/handler')
    def put(self, name):
        ''' upload new model
            params in FormData:
                - code
                - modules
        '''

        params = prepare_formdata()

        code_file_path = params['code'].name.decode()
        try:
            module_file_path = params['modules'].name.decode()
        except KeyError:
            module_file_path = Path(code_file_path).parent / 'requirements.txt'
            module_file_path.touch()
            module_file_path = str(module_file_path)

        connection_args = {
            'code': code_file_path,
            'modules': module_file_path,
            'mode': params.get('mode'),
            'type': params.get('type')
        }

        ast_query = CreateMLEngine(
            name=Identifier(name),
            handler='byom',
            params=connection_args
        )
        sql_session = SessionController()
        command_executor = ExecuteCommands(sql_session)
        command_executor.execute_command(ast_query)

        return http_response(HTTPStatus.OK)
