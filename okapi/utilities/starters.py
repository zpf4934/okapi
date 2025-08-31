def start_http(*args, **kwargs):
    from okapi.utilities.log import initialize_logging

    initialize_logging("http")

    from okapi.api.http.start import start

    start(*args, **kwargs)


def start_mysql(*args, **kwargs):
    from okapi.utilities.log import initialize_logging

    initialize_logging("mysql")

    from okapi.api.mysql.start import start

    start(*args, **kwargs)


def start_mongo(*args, **kwargs):
    from okapi.utilities.log import initialize_logging

    initialize_logging("mongo")

    from okapi.api.mongo.start import start

    start(*args, **kwargs)


def start_postgres(*args, **kwargs):
    from okapi.utilities.log import initialize_logging

    initialize_logging("postgres")

    from okapi.api.postgres.start import start

    start(*args, **kwargs)


def start_tasks(*args, **kwargs):
    from okapi.utilities.log import initialize_logging

    initialize_logging("tasks")

    from okapi.interfaces.tasks.task_monitor import start

    start(*args, **kwargs)


def start_ml_task_queue(*args, **kwargs):
    from okapi.utilities.log import initialize_logging

    initialize_logging("ml_task_queue")

    from okapi.utilities.ml_task_queue.consumer import start

    start(*args, **kwargs)


def start_scheduler(*args, **kwargs):
    from okapi.utilities.log import initialize_logging

    initialize_logging("scheduler")

    from okapi.interfaces.jobs.scheduler import start

    start(*args, **kwargs)


def start_mcp(*args, **kwargs):
    """Start the MCP server"""
    from okapi.utilities.log import initialize_logging

    initialize_logging("mcp")

    from okapi.api.mcp.start import start

    start(*args, **kwargs)


def start_litellm(*args, **kwargs):
    """Start the LiteLLM server"""
    from okapi.utilities.log import initialize_logging

    initialize_logging("litellm")

    from okapi.api.litellm.start import start

    start(*args, **kwargs)


def start_a2a(*args, **kwargs):
    """Start the A2A server as a subprocess of the main MindsDB process"""
    from okapi.utilities.log import initialize_logging

    initialize_logging("a2a")

    from okapi.api.a2a.run_a2a import main

    # Extract configuration from the global config
    from okapi.utilities.config import Config

    config = Config()
    a2a_config = config.get("api", {}).get("a2a", {})

    # Pass configuration to the A2A main function
    main(a2a_config, *args, **kwargs)
