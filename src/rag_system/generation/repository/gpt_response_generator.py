from langchain_core.language_models import BaseChatModel
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import Runnable
from langchain_openai import ChatOpenAI

from src.rag_system.generation.domain.answer import Answer
from src.rag_system.generation.domain.context import Context
from src.rag_system.search.domain.query import Query
from src.rag_system.generation.application.rag_context_prompt_builder import build_rag_context_prompt
from src.rag_system.generation.repository.response_generator_prompt import SYSTEM_PROMPT
from src.rag_system.generation.repository.response_generator_interface import ResponseGenerator


class GPTResponseGenerator(ResponseGenerator):
    def __init__(
        self,
        model_name: str,
        system_prompt: str = SYSTEM_PROMPT,
        temperature: float = 0,
        request_timeout: int = 30,
    ) -> None:
        self.model_name = model_name
        self._model = self._init_model(model_name, temperature, request_timeout)
        self._base_chain = self._generate_chain(system_prompt)

    def generate(self, query: Query, context: Context) -> Answer:
        response = self._base_chain.invoke(
            {
                "context": build_rag_context_prompt(context),
                "query": query.value,
            }
        )
        return Answer(text=response)

    @staticmethod
    def _init_model(
        model_name: str, temperature: float, request_timeout: int
    ) -> BaseChatModel:
        return ChatOpenAI(
            model=model_name,
            temperature=temperature,
            timeout=request_timeout,
        )

    def _generate_chain(self, system_prompt: str) -> Runnable:
        prompt_template = ChatPromptTemplate.from_messages(
            [
                ("system", system_prompt),
                (
                    "human",
                    "<CONTEXT>{context}</CONTEXT>\n<QUERY>{query}</QUERY>",
                ),
            ]
        )
        return prompt_template | self._model | StrOutputParser()
