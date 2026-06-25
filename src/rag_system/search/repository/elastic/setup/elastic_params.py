from dataclasses import dataclass


@dataclass(kw_only=True)
class ElasticParams:
    url: str
    api_key: str
    request_timeout: int = 3600

    def __post_init__(self):
        if not self.url:
            raise ValueError("Elasticsearch URL is required")
