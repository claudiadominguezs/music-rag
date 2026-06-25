import os
from pathlib import Path

from dotenv import load_dotenv
from elasticsearch import Elasticsearch

from src.rag_system.search.repository.elastic.setup.elastic_params import ElasticParams
from src.shared.logger.logger import Logger

logger = Logger("elastic_client")


def load_config(env_file: Path | None = None) -> ElasticParams:
    if env_file:
        load_dotenv(env_file)
    else:
        load_dotenv()

    url = os.getenv("ES_LOCAL_URL")
    api_key = os.getenv("ES_LOCAL_API_KEY")

    if not url or not api_key:
        raise ValueError("Missing environment variables")

    return ElasticParams(url=url, api_key=api_key)


def create_elasticsearch_client(config: ElasticParams) -> Elasticsearch:
    if not config.url or not config.api_key:
        raise ValueError("Missing environment variables")

    client = Elasticsearch(
        config.url, api_key=config.api_key, request_timeout=config.request_timeout
    )

    if not client.ping():
        logger.error("Elasticsearch not reachable")
        raise ConnectionError("Elastic down")

    logger.info("Connected to Elasticsearch successfully")

    return client
