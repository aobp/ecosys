from __future__ import annotations

from app.models import ChatResponse, MarketingPlan, OrderRecord, PaymentReceipt, RoleName
from app.repository import CommerceRepository


class CommerceWorldService:
    def __init__(self, repo: CommerceRepository):
        self.repo = repo

    def bootstrap(self) -> None:
        self.repo.bootstrap()

    def chat(self, role: RoleName, message: str) -> ChatResponse:
        snapshot = self.repo.world_snapshot()
        overview = self.repo.merchant_overview()

        if role == "customer":
            if any(token in message for token in ["推荐", "适合", "买", "下单", "通勤", "早餐", "家居"]):
                product = snapshot.products[0] if "通勤" in message else snapshot.products[min(2, len(snapshot.products) - 1)]
                return ChatResponse(
                    role=role,
                    answer=f"推荐你关注“{product.name}”，它适合当前场景，支持 {product.logistics_mode}，供应方是 {product.supplier_name}。",
                    suggested_action="可以直接输入商品 ID 下单，或切换到商家视角查看库存链路。",
                    data={"product": product.model_dump()},
                )
            if "物流" in message:
                return ChatResponse(
                    role=role,
                    answer="当前系统支持物流接单、揽收、运输和异常回传。下单后可按订单号查询轨迹。",
                    suggested_action="先创建订单，然后查看物流事件。",
                    data={"metrics": snapshot.metrics},
                )
        if role == "merchant":
            return ChatResponse(
                role=role,
                answer=f"当前共有 {overview.low_stock_count} 个低库存商品，{overview.supplier_alerts} 个供应预警，物流队列 {overview.logistics_queue} 单。",
                suggested_action="建议先查看低库存清单，并触发营销计划或补货动作。",
                data=overview.model_dump(),
            )
        if role == "payment":
            return ChatResponse(
                role=role,
                answer="支付侧负责确认支付成功、退款结果回传和风险标记，目前使用 MockPay 模拟。",
                suggested_action="提交订单时会自动触发支付回执。",
                data={"provider": "MockPay"},
            )
        if role == "platform":
            return ChatResponse(
                role=role,
                answer="平台中枢已接管多角色视图、库存联动、活动计划与物流协同。",
                suggested_action="通过商家控制台查看平台指标与任务分发。",
                data=snapshot.metrics,
            )
        return ChatResponse(
            role=role,
            answer="当前角色已接入电商世界，可以继续扩展更细的业务脚本。",
            suggested_action="优先跑通推荐、下单、支付、发货和物流主链路。",
            data=snapshot.metrics,
        )

    def place_order(self, customer_name: str, product_id: int, quantity: int, address: str, payment_method: str) -> dict:
        order: OrderRecord = self.repo.create_order(
            customer_name=customer_name,
            product_id=product_id,
            quantity=quantity,
            address=address,
        )
        payment = PaymentReceipt(
            order_id=order.order_id,
            provider=payment_method,
            status="success",
            message="支付成功，结果已同步给支付 Agent 与商家管理 Agent。",
        )
        return {
            "order": order.model_dump(),
            "payment": payment.model_dump(),
            "merchant_overview": self.repo.merchant_overview().model_dump(),
            "logistics": [item.model_dump() for item in self.repo.list_logistics(order.order_id)],
        }

    def generate_marketing_plan(self) -> MarketingPlan:
        low_stock = self.repo.merchant_overview().low_stock_products
        plan = MarketingPlan(
            title="社区与门店春季联动活动",
            insight="围绕社区家庭购买、超市补货和便利店即时消费，优先推广高周转商品。",
            channels=["首页地图热区", "门店橱窗", "超市快闪", "节日推送"],
            estimated_cost=2880.0,
            expected_uplift=f"预计提升 {max(12, len(low_stock) * 5)}% 转化，并带动门店库存周转。",
        )
        self.repo.save_marketing_plan(plan)
        return plan
