# pip install langchain-mcp-adapters langchain-openai
import asyncio
from langchain_mcp_adapters.client import MultiServerMCPClient  # 核心组件

async def main():
    client = MultiServerMCPClient(
        {
            "math": {
                "command": "npx",
                "args": ["-y", "mcp-echarts"],
                "transport": "stdio",
            }
        }
    )
    tools = await client.get_tools()
    print(tools)

# 运行异步函数
asyncio.run(main())