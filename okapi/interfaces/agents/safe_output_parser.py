import re
import json
from typing import Union
from json import JSONDecodeError

from langchain_core.agents import AgentAction, AgentFinish

from langchain.agents.agent import AgentOutputParser
from langchain.agents.output_parsers import OpenAIFunctionsAgentOutputParser, JSONAgentOutputParser
from langchain.agents.conversational.prompt import FORMAT_INSTRUCTIONS
from langchain_core.agents import AgentAction, AgentActionMessageLog, AgentFinish
from langchain_core.exceptions import OutputParserException
from langchain_core.outputs import ChatGeneration, Generation
from langchain_core.utils.json import parse_json_markdown
from langchain_core.messages import (
    AIMessage,
    BaseMessage,
)

from okapi.utilities import log

logger = log.getLogger(__name__)


class SafeOutputParser(AgentOutputParser):
    '''Output parser for the conversational agent that does not throw OutputParserException.'''

    ai_prefix: str = 'AI'
    '''Prefix to use before AI output.'''

    format_instructions: str = FORMAT_INSTRUCTIONS
    '''Default formatting instructions'''

    def get_format_instructions(self) -> str:
        '''Returns formatting instructions for the given output parser.'''
        return self.format_instructions

    def parse(self, text: str) -> Union[AgentAction, AgentFinish]:
        '''Parses outputted text from an LLM.

        Args:
            text (str): Outputted text to parse.

        Returns:
            output (str): Parsed text to an Agent step.
        '''
        regex = r'Action: (.*?)[\n]*Action Input:([\s\S]*)'
        match = re.search(regex, text, re.DOTALL)
        if match is not None:
            action = match.group(1)
            action_input = match.group(2)
            return AgentAction(action.strip(), action_input.strip(' ').strip('"'), text)
        output = text
        if f'{self.ai_prefix}:' in text:
            output = text.split(f'{self.ai_prefix}:')[-1].strip()
        return AgentFinish(
            {'output': output}, text
        )

    @property
    def _type(self) -> str:
        return 'conversational'

class SafeOpenAIFunctionsOutputParser(OpenAIFunctionsAgentOutputParser):
    '''安全的OpenAI Functions输出解析器，不抛出异常。'''

    format_instructions: str = FORMAT_INSTRUCTIONS

    def get_format_instructions(self) -> str:
        return self.format_instructions
    
    @staticmethod
    def _parse_ai_message(message: BaseMessage) -> Union[AgentAction, AgentFinish]:
        """Parse an AI message."""
        if not isinstance(message, AIMessage):
            msg = f"Expected an AI message got {type(message)}"
            raise TypeError(msg)

        function_call = message.additional_kwargs.get("tool_calls")

        if function_call:
            if isinstance(function_call, list) and len(function_call) > 0:
                function_call = function_call[0]['function']
            function_name = function_call["name"]
            try:
                if len(function_call["arguments"].strip()) == 0:
                    # OpenAI returns an empty string for functions containing no args
                    _tool_input = {}
                else:
                    # otherwise it returns a json object
                    _tool_input = json.loads(function_call["arguments"], strict=False)
            except JSONDecodeError as e:
                msg = (
                    f"Could not parse tool input: {function_call} because "
                    f"the `arguments` is not valid JSON."
                )
                raise OutputParserException(msg) from e

            # HACK HACK HACK:
            # The code that encodes tool input into Open AI uses a special variable
            # name called `__arg1` to handle old style tools that do not expose a
            # schema and expect a single string argument as an input.
            # We unpack the argument here if it exists.
            # Open AI does not support passing in a JSON array as an argument.
            if "__arg1" in _tool_input:
                tool_input = _tool_input["__arg1"]
            else:
                tool_input = _tool_input

            content_msg = f"responded: {message.content}\n" if message.content else "\n"
            log = f"\nInvoking: `{function_name}` with `{tool_input}`\n{content_msg}\n"
            return AgentActionMessageLog(
                tool=function_name,
                tool_input=tool_input,
                log=log,
                message_log=[message],
            )

        return AgentFinish(
            return_values={"output": message.content},
            log=str(message.content),
        )

    def parse_result(
        self,
        result: list[Generation],
        *,
        partial: bool = False,
    ) -> Union[AgentAction, AgentFinish]:
        if not isinstance(result[0], ChatGeneration):
            msg = "This output parser only works on ChatGeneration output"
            raise ValueError(msg)  # noqa: TRY004
        message = result[0].message
        return self._parse_ai_message(message)

    def parse(self, text: str) -> Union[AgentAction, AgentFinish]:
        msg = "Can only parse messages"
        raise ValueError(msg)


    # def parse(self, text: str) -> Union[AgentAction, AgentFinish]:
    #     '''Parses outputted text from an LLM.

    #     Args:
    #         text (str): Outputted text to parse.

    #     Returns:
    #         output (str): Parsed text to an Agent step.
    #     '''
    #     regex = r'Action: (.*?)[\n]*Action Input:([\s\S]*)'
    #     match = re.search(regex, text, re.DOTALL)
    #     if match is not None:
    #         action = match.group(1)
    #         action_input = match.group(2)
    #         return AgentAction(action.strip(), action_input.strip(' ').strip('"'), text)
    #     output = text
    #     if f'{self.ai_prefix}:' in text:
    #         output = text.split(f'{self.ai_prefix}:')[-1].strip()
    #     return AgentFinish(
    #         {'output': output}, text
    #     )

    @property
    def _type(self) -> str:
        return 'openai-functions-agent'
    
class SafeJSONAgentOutputParser(JSONAgentOutputParser):
    """Parses tool invocations and final answers in JSON format.

    Expects output to be in one of two formats.

    If the output signals that an action should be taken,
    should be in the below format. This will result in an AgentAction
    being returned.

    ```
    {
      "action": "search",
      "action_input": "2+2"
    }
    ```

    If the output signals that a final answer should be given,
    should be in the below format. This will result in an AgentFinish
    being returned.

    ```
    {
      "action": "Final Answer",
      "action_input": "4"
    }
    ```
    """

    def parse(self, text: str) -> Union[AgentAction, AgentFinish]:
        try:
            response = parse_json_markdown(text)
            if isinstance(response, list):
                # gpt turbo frequently ignores the directive to emit a single action
                logger.warning("Got multiple action responses: %s", response)
                response = response[0]
            if response["action"] == "Final Answer":
                return AgentFinish({"output": response["action_input"]}, text)
            action_input = response.get("action_input", {})
            if action_input is None:
                action_input = {}
            return AgentAction(response["action"], action_input, text)
        except Exception as e:
            msg = f"Could not parse LLM output: {text}"
            return AgentFinish(
                {'output': text}, text
            )
    @property
    def _type(self) -> str:
        return "json-agent"