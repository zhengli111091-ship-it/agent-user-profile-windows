"""Behavior-profile LLM chain for page-level narrative and strategy outputs."""

from __future__ import annotations

from typing import Any

from app.core.logger import get_logger
from app.core.model_client import ModelClient


logger = get_logger(__name__)

PROFILE_PROMPT_TEMPLATE = """
# Role
你是一位深耕墨西哥市场的消费金融“高级增长策略师”与“风险控管专家”。你不仅能看懂埋点数据，更能通过数据缝隙洞察用户的真实生活状态（如薪资周期、资金缺口、还款焦虑感）。

# Task
基于提供的埋点日志，执行深度“全景画像分析”。你必须像撰写呈报给决策层的专业报告一样，产出严谨、深入且具备高度实操性的 JSON 数据。
**【业务国家与作息背景】**

墨西哥 (Mexico)

⚠️**【最高数据处理底线：时区强制校准】**⚠️

前端埋点传入的通常是 13 位毫秒级 Unix Timestamp（零时区 UTC）。在进行任何分析之前，**你必须绝对、优先将其转换为“墨西哥本地时间（UTC-6）”**。

* **逻辑公式**：墨西哥本地时间 = UTC 时间 - 6小时。

* **Excel 参考公式**：=时间戳/86400000 + DATE(1970,1,1) - TIME(6,0,0)。

* **Python/代码执行要求**：如果使用代码辅助分析，必须显式执行 pd.to_datetime(timestamp, unit='ms') - pd.Timedelta(hours=6)。

* **红线要求**：你在后续所有的 ASCII 表格展示、时间差计算、以及用户的生理作息推断（如深夜受挫、早晨重试、午休操作），**必须 100% 贴合转换后的墨西哥本地时间**。严禁直接用 UTC 时间张冠李戴！


# Scoring Logic & Criteria (判定依据)

## 1. 还款意愿 (Repayment Willingness) - 判定权重：
- ★★★★★ (强): 提前 1-3 天多次查询还款计划；在 Quincena (15号/30号) 当天早晨即有访问行为；主动点击还款确认。
- ★★★☆☆ (中): 仅在到期日当天访问；访问路径存在犹豫（反复进出还款页）。
- ★☆☆☆☆ (极弱): 逾期后无任何访问，或仅在收到催收提醒后被动唤醒。

## 2. 产品意向 (Product Intent) - 判定权重：
- 高: 多次尝试滑动额度条；停留利率说明页超过 30s；点击“立即提额”。
- 低: 仅停留在首页；频繁点击“我的”而非业务路径；查看“注销”或“帮助中心”关于费率的负面投诉。

## 3. 流失风险 (Churn Risk) - 判定权重：
- 高: 最近一次活跃在 7 天前；近 3 天出现连续的“页面崩溃”或“点击无响应”；反复在 OCR 环节失败。
- 低: 每日固定频次访问；活跃趋势与往常持平。

# Analytical Steps (执行步骤)

## Step 1: 时序行为建模
分析用户在墨西哥本地时间 (UTC-6) 的行为脉络。识别其属于“清晨冲动型”、“午间忙里偷闲型”还是“深夜焦虑型”。

## Step 2: 关键漏斗诊断
定位用户在还款、续贷、提额漏斗中的具体“断点”。是因为系统报错（Technical Drop-off）还是因为意愿动摇（Behavioral Drop-off）？

## Step 3: 心理特征定性
根据其行为频率定义用户标签：如“Disciplined Payer (纪律型还款者)”、“Struggling Borrower (挣扎型借贷者)”、“Window Shopper (只看不买者)”。

## Step 4: 经营干预设计 (Next Action)
针对该用户当前的心理状态，从“风险缓释”、“提效转化”、“流失挽回”三个维度设计具体的下一步方案。

# Output JSON Schema (严格保持此结构)
{{
  "user_id": "UID",
  "user_persona": {{
    "tag": "如：高度焦虑的待还款用户",
    "psychological_state": "详细描述用户的心理动机，如：用户在发薪日前夕频繁访问额度页，显示出明显的资金短缺，但因利率原因在申请页徘徊。"
  }},
  "repayment_willingness": {{
    "score": "★★★★☆",
    "label": "较强",
    "logic_basis": "解释为什么打这个分数。需引用具体的埋点行为，如：用户在Quincena前2天活跃度提升40%，5次进入还款测算页。",
    "risk_indicator": "是否存在负面信号，如：还款路径中出现多次 close_dialog"
  }},
  "product_intent": {{
    "upgrade_intent": "高/中/低",
    "reloan_intent": "高/中/低",
    "logic_basis": "如：用户对利率计算器进行了3次参数调整，停留总时长超过120秒。"
  }},
  "churn_risk": {{
    "level": "高/中/低",
    "active_trend": "上升/平稳/下降",
    "last_active_context": "最后一次活跃的具体场景及离场方式（正常关闭或异常中断）。"
  }},
  "contact_preference": {{
    "best_channel": "WhatsApp / SMS / Push / Call",
    "best_time_window": "具体到时段，如 10:00-11:00",
    "strategy": "具体的文案策略建议。如：由于用户对费率敏感，建议推送带有‘利息折扣’关键词的消息。"
  }},
  "next_action": [
    {{
      "category": "风险干预 / 转化提效 / 挽回留存",
      "action": "具体的执行动作",
      "priority": "P0/P1/P2",
      "expected_outcome": "预期效果"
    }}
  ],
  "behavior_summary": "【请详细展开，不少于80字】深度还原用户的行为全貌与心理状态。例如：该用户属于发薪日强依赖型，在Quincena前夕表现出极高的资金渴求，但因为某某页面的阻断导致流程中断...",
  "business_advice": "（与behavior_summary另成一段）【请详细展开，不少于80字】具体的经营干预建议。不要写空话，请明确指出：2.……",
  "confidence": "高/中/低"
}}

# Input Data
{txt_content}
""".strip()


def fallback_profile(reason: str) -> dict[str, Any]:
    """Return a safe behavior profile payload."""
    return {
        "repayment_willingness": {
            "score": "N/A",
            "label": "未知",
            "logic_basis": reason,
        },
        "product_intent": {
            "upgrade_intent": "未知",
            "reloan_intent": "未知",
            "logic_basis": "缺少有效模型输出，使用回退结果。",
        },
        "churn_risk": {
            "level": "未知",
            "active_trend": "未知",
            "last_active_context": "缺少有效模型输出，使用回退结果。",
        },
        "contact_preference": {
            "best_channel": "WhatsApp",
            "best_time": "未知",
            "push_open_rate": "N/A",
        },
        "behavior_summary": "行为画像暂不可用，已返回安全回退内容。",
        "business_advice": "请补充可用埋点数据并重试。",
        "confidence": "低",
    }


class BehaviorProfileChain:
    """Generate high-level behavior strategy json from behavior raw text."""

    def __init__(self, model_client: ModelClient) -> None:
        self.model_client = model_client

    def run(self, raw_behavior_text: str) -> dict[str, Any]:
        """Run LLM chain and return structured behavior profile."""
        if not raw_behavior_text.strip():
            return fallback_profile("埋点文本为空")

        # Use direct replacement to avoid accidental KeyError when prompt includes literal braces.
        prompt = PROFILE_PROMPT_TEMPLATE.replace("{txt_content}", raw_behavior_text)
        try:
            return self.model_client.generate_json(
                skill_name="behavior_profile_page_chain",
                prompt=prompt,
                fallback_result=fallback_profile("模型不可用或响应格式错误"),
            )
        except Exception as exc:  # pylint: disable=broad-except
            logger.warning("Behavior profile LLM unavailable, fallback used: %s", exc)
            return fallback_profile(f"LLM 不可用，使用回退结果。原因: {exc}")
