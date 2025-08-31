from http import HTTPStatus

from flask import request
from flask_restx import Resource

from okapi.api.http.namespaces.configs.projects import ns_conf
from okapi.api.http.utils import http_response
from okapi.metrics.metrics import api_endpoint_metrics

from okapi.interfaces.jobs.jobs_controller import JobsController, parse_job_date


@ns_conf.route('/<project_name>/jobs')
class JobsResource(Resource):
    @ns_conf.doc('list_jobs')
    @api_endpoint_metrics('GET', '/jobs')
    def get(self, project_name):
        """ List all jobs in a project """
        jobs_controller = JobsController()
        return http_response(HTTPStatus.OK, data=jobs_controller.get_list(project_name))

    @ns_conf.doc('create_job')
    @api_endpoint_metrics('POST', '/jobs')
    def post(self, project_name):
        """Create a job in a project"""

        # Check for required parameters.
        if 'job' not in request.json:
            return http_response(
                HTTPStatus.BAD_REQUEST,
                'Missing parameter',
                'Must provide "job" parameter in POST body'
            )

        job = request.json['job']

        name = job.pop('name')
        if job['start_at'] is not None:
            job['start_at'] = parse_job_date(job['start_at'])
        if job['end_at'] is not None:
            job['end_at'] = parse_job_date(job['end_at'])

        jobs_controller = JobsController()

        create_job_name = jobs_controller.add(name, project_name, **job)
        return http_response(HTTPStatus.OK, data=jobs_controller.get(create_job_name, project_name))


@ns_conf.route('/<project_name>/jobs/<job_name>')
class JobResource(Resource):
    @ns_conf.doc('get_job')
    @api_endpoint_metrics('GET', '/jobs/job')
    def get(self, project_name, job_name):
        """Gets a job by name"""

        jobs_controller = JobsController()
        job_info = jobs_controller.get(job_name, project_name)
        if job_info is not None:
            return http_response(HTTPStatus.OK, data=job_info)

        return http_response(
            HTTPStatus.NOT_FOUND,
            'Job not found',
            f'Job with name {job_name} does not exist'
        )

    @ns_conf.doc('delete_job')
    @api_endpoint_metrics('DELETE', '/jobs/job')
    def delete(self, project_name, job_name):
        """Deletes a job by name"""

        jobs_controller = JobsController()
        jobs_controller.delete(job_name, project_name)
        return http_response(HTTPStatus.NO_CONTENT)


@ns_conf.route('/<project_name>/jobs/<job_name>/history')
class JobsHistory(Resource):
    @ns_conf.doc('job_history')
    @api_endpoint_metrics('GET', '/jobs/job/history')
    def get(self, project_name, job_name):
        """Get history of job calls"""

        jobs_controller = JobsController()
        if jobs_controller.get(job_name, project_name) is None:
            return http_response(
                HTTPStatus.NOT_FOUND,
                'Job not found',
                f'Job with name {job_name} does not exist'
            )
        history = jobs_controller.get_history(job_name, project_name)
        for his in history:
            if his.get("run_start"):
                his["run_start"] = his["run_start"].strftime('%Y-%m-%d %H:%M:%S')
            if his.get("run_end"):
                his["run_end"] = his["run_end"].strftime('%Y-%m-%d %H:%M:%S')
        return http_response(HTTPStatus.OK, data=history)
