from http import HTTPStatus

from flask import request
from flask_restx import Resource

from okapi.api.http.utils import http_response
from okapi.api.http.namespaces.configs.projects import ns_conf
from okapi.api.executor.controllers.session_controller import SessionController
from okapi.metrics.metrics import api_endpoint_metrics
from okapi.utilities.exception import EntityNotExistsError


@ns_conf.route('/<project_name>/views')
class ViewsList(Resource):
    @ns_conf.doc('list_views')
    @api_endpoint_metrics('GET', '/views')
    def get(self, project_name):
        '''List all views'''
        session = SessionController()
        try:
            project = session.database_controller.get_project(project_name)
        except EntityNotExistsError:
            return http_response(
                HTTPStatus.NOT_FOUND,
                'Project not found',
                f'Project name {project_name} does not exist'
            )

        all_views = project.get_views()
        all_view_objs = []
        # Only want to return relevant fields to the user.
        for view in all_views:
            all_view_objs.append({
                'id': view['metadata']['id'],
                'name': view['name'],
                'query': view['query']
            })
        return http_response(HTTPStatus.OK, data=all_view_objs)

    @ns_conf.doc('create_view')
    @api_endpoint_metrics('POST', '/views')
    def post(self, project_name):
        '''Create a new view'''
        if 'view' not in request.json:
            return http_response(HTTPStatus.BAD_REQUEST, 'Wrong argument', 'Must provide "view" parameter in POST body')
        session = SessionController()
        view_obj = request.json['view']
        if 'name' not in view_obj:
            return http_response(HTTPStatus.BAD_REQUEST, 'Wrong argument', 'Missing "name" field for view')
        if 'query' not in view_obj:
            return http_response(HTTPStatus.BAD_REQUEST, 'Wrong argument', 'Missing "query" field for view')
        name = view_obj['name']
        query = view_obj['query']

        try:
            project = session.database_controller.get_project(project_name)
        except EntityNotExistsError:
            return http_response(HTTPStatus.NOT_FOUND, 'Not found', f'Project name {project_name} does not exist')

        if project.get_view(name) is not None:
            return http_response(HTTPStatus.CONFLICT, 'Name conflict', f'View with name {name} already exists.')

        project.create_view(name, query)
        created_view = project.get_view(name)
        # Only want to return relevant fields to the user.
        return http_response(HTTPStatus.CREATED, data={
            'id': created_view['metadata']['id'],
            'name': created_view['name'],
            'query': created_view['query']
        })


@ns_conf.route('/<project_name>/views/<view_name>')
class ViewResource(Resource):
    @ns_conf.doc('get_view')
    @api_endpoint_metrics('GET', '/views/view')
    def get(self, project_name, view_name):
        '''Get a view by name'''
        session = SessionController()
        try:
            project = session.database_controller.get_project(project_name)
        except EntityNotExistsError:
            return http_response(HTTPStatus.NOT_FOUND, 'Project not found', f'Project name {project_name} does not exist')

        view = project.get_view(view_name)
        if view is None:
            return http_response(HTTPStatus.NOT_FOUND, 'View not found', f'View with name {view_name} does not exist')

        # Only want to return relevant fields to the user.
        return http_response(HTTPStatus.OK, data={
                                                'id': view['metadata']['id'],
                                                'name': view['name'],
                                                'query': view['query']
                                            })

    @ns_conf.doc('update_view')
    @api_endpoint_metrics('PUT', '/views/view')
    def put(self, project_name, view_name):
        '''Updates or creates a view'''
        if 'view' not in request.json:
            return http_response(HTTPStatus.BAD_REQUEST, 'Wrong argument', 'Must provide "view" parameter in PUT body')
        request_view = request.json['view']
        session = SessionController()
        try:
            project = session.database_controller.get_project(project_name)
        except EntityNotExistsError:
            return http_response(HTTPStatus.NOT_FOUND, 'Project not found', f'Project name {project_name} does not exist')

        existing_view = project.get_view(view_name)
        if existing_view is None:
            # Create
            if 'query' not in request_view:
                return http_response(HTTPStatus.BAD_REQUEST, 'Wrong argument', 'Missing "query" field for new view')
            project.create_view(view_name, request_view['query'])
            created_view = project.get_view(view_name)
            # Only want to return relevant fields to the user.
            return http_response(HTTPStatus.CREATED, data={
                'id': created_view['metadata']['id'],
                'name': created_view['name'],
                'query': created_view['query']
            })

        new_query = existing_view['query']
        if 'query' in request_view:
            new_query = request_view['query']
            project.update_view(view_name, new_query)

        existing_view = project.get_view(view_name)
        # Only want to return relevant fields to the user.
        return http_response(HTTPStatus.OK, data={
                'id': existing_view['metadata']['id'],
                'name': existing_view['name'],
                'query': existing_view['query']
            })

    @ns_conf.doc('delete_view')
    @api_endpoint_metrics('DELETE', '/views/view')
    def delete(self, project_name, view_name):
        '''Deletes a view by name'''
        session = SessionController()
        try:
            project = session.database_controller.get_project(project_name)
        except EntityNotExistsError:
            return http_response(HTTPStatus.NOT_FOUND, 'Project not found', f'Project name {project_name} does not exist')

        if project.get_view(view_name) is None:
            return http_response(HTTPStatus.NOT_FOUND, 'View not found', f'View with name {view_name} does not exist')

        project.delete_view(view_name)
        return http_response(HTTPStatus.NO_CONTENT)
