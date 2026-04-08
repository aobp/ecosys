const state = {
    role: "customer",
};

async function postJson(url, payload) {
    const response = await fetch(url, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
    });
    const data = await response.json();
    if (!response.ok) {
        throw new Error(data.detail || "Request failed");
    }
    return data;
}

function bindRoleButtons() {
    const buttons = document.querySelectorAll(".role-btn");
    buttons.forEach((button) => {
        if (button.dataset.role === state.role) {
            button.classList.add("active");
        }
        button.addEventListener("click", () => {
            state.role = button.dataset.role;
            buttons.forEach((item) => item.classList.remove("active"));
            button.classList.add("active");
        });
    });
}

function bindChat() {
    const send = document.getElementById("chat-send");
    const message = document.getElementById("chat-message");
    const result = document.getElementById("chat-result");
    if (!send || !message || !result) return;

    send.addEventListener("click", async () => {
        result.textContent = "角色处理中...";
        try {
            const data = await postJson("/api/chat", {
                role: state.role,
                message: message.value.trim(),
            });
            result.textContent = JSON.stringify(data, null, 2);
        } catch (error) {
            result.textContent = error.message;
        }
    });
}

function bindOrder() {
    const submit = document.getElementById("submit-order");
    const result = document.getElementById("order-result");
    if (!submit || !result) return;

    submit.addEventListener("click", async () => {
        result.textContent = "正在提交订单...";
        try {
            const data = await postJson("/api/orders", {
                customer_name: document.getElementById("customer-name").value,
                product_id: Number(document.getElementById("product-id").value),
                quantity: Number(document.getElementById("quantity").value),
                address: document.getElementById("address").value,
                payment_method: "MockPay",
            });
            result.textContent = JSON.stringify(data, null, 2);
        } catch (error) {
            result.textContent = error.message;
        }
    });
}

function bindMarketing() {
    const trigger = document.getElementById("trigger-marketing");
    const result = document.getElementById("marketing-result");
    if (!trigger || !result) return;

    trigger.addEventListener("click", async () => {
        result.textContent = "营销 Agent 生成中...";
        try {
            const data = await postJson("/api/merchant/marketing", {});
            result.textContent = JSON.stringify(data, null, 2);
        } catch (error) {
            result.textContent = error.message;
        }
    });
}

bindRoleButtons();
bindChat();
bindOrder();
bindMarketing();
