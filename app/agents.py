from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

from pydantic_ai import Agent
from pydantic_ai.mcp import MCPServerStdio
from pydantic_ai.models.openai import OpenAIChatModel
from pydantic_ai.models.test import TestModel
from pydantic_ai.providers.openai import OpenAIProvider

from app.config import Settings


def build_runtime_model(settings: Settings) -> Any:
    if settings.llm_enabled and not settings.default_use_test_model:
        provider = OpenAIProvider(
            base_url=settings.openai_base_url,
            api_key=settings.openai_api_key,
        )
        return OpenAIChatModel(settings.llm_model, provider=provider)
    return TestModel()


def build_world_toolset(project_root: Path) -> MCPServerStdio:
    return MCPServerStdio(
        command=sys.executable,
        args=["-m", "app.protocols.mcp_server"],
        cwd=project_root,
        tool_prefix="world",
    )


def build_customer_agent(settings: Settings, project_root: Path) -> Agent[Any, str]:
    return Agent(
        build_runtime_model(settings),
        name="customer-world-agent",
        output_type=str,
        instructions=(
            "你是消费者购物助手，理解社区、超市、便利店、门店和物流相关的购物需求。"
            "优先结合 MCP world 工具理解库存、供应与门店履约场景。"
        ),
        toolsets=[build_world_toolset(project_root)],
        defer_model_check=True,
    )


def build_merchant_agent(settings: Settings, project_root: Path) -> Agent[Any, str]:
    return Agent(
        build_runtime_model(settings),
        name="merchant-management-agent",
        output_type=str,
        instructions=(
            "你是商家管理 agent，关注库存联动、页面展示、供应补货、物流接单和营销触发。"
            "必要时调用 world MCP 工具获取低库存和订单上下文。"
        ),
        toolsets=[build_world_toolset(project_root)],
        defer_model_check=True,
    )


def build_payment_agent(settings: Settings, project_root: Path) -> Agent[Any, str]:
    return Agent(
        build_runtime_model(settings),
        name="payment-provider-agent",
        output_type=str,
        instructions="你是支付 agent，负责支付成功、退款和状态回传。",
        toolsets=[build_world_toolset(project_root)],
        defer_model_check=True,
    )


def build_protocol_apps(settings: Settings, project_root: Path) -> dict[str, Any]:
    apps: dict[str, Any] = {}
    customer_agent = build_customer_agent(settings, project_root)
    merchant_agent = build_merchant_agent(settings, project_root)
    payment_agent = build_payment_agent(settings, project_root)

    try:
        apps["a2a_customer"] = customer_agent.to_a2a(
            name="Customer Agent",
            description="Customer-facing ecommerce assistant",
            url="http://127.0.0.1:8000/protocols/a2a/customer",
        )
        apps["a2a_merchant"] = merchant_agent.to_a2a(
            name="Merchant Agent",
            description="Merchant operations and inventory agent",
            url="http://127.0.0.1:8000/protocols/a2a/merchant",
        )
        apps["a2a_payment"] = payment_agent.to_a2a(
            name="Payment Agent",
            description="Payment provider callback agent",
            url="http://127.0.0.1:8000/protocols/a2a/payment",
        )
    except Exception:
        apps["a2a_error"] = "A2A extra dependencies are not available in the current environment."

    try:
        apps["ag_ui_customer"] = customer_agent.to_ag_ui(debug=True)
    except Exception:
        apps["ag_ui_error"] = "AG-UI extra dependencies are not available in the current environment."

    return apps
