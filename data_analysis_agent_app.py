"""
业务数据分析 Agent - 完整可运行 Demo

功能：
1. 用户用自然语言提问，例如：
   - 为什么上周转化率下降？
   - 这次活动 ROI 是否达标？
   - 最近新用户留存变差的原因是什么？
2. Agent 自动完成：
   - 问题理解
   - 指标识别
   - 分析计划拆解
   - SQL 生成
   - 数据查询
   - 异常检测
   - 多维归因
   - 报告生成
3. 内置示例 SQLite 数据库，无需外部数据库即可运行。

运行方式：
    pip install pandas numpy tabulate
    python data_analysis_agent_app.py

说明：
这是一个可落地的 Agent 框架 Demo。真实业务中可以把 SQLiteConnector 替换为 MySQL、PostgreSQL、ClickHouse、BigQuery、Hive 或公司内部 BI 接口。
"""

from __future__ import annotations

import sqlite3
import random
import re
from dataclasses import dataclass, field
from datetime import date, timedelta
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
from tabulate import tabulate


# =============================
# 1. 数据库初始化
# =============================

DB_PATH = "business_demo.db"


def init_demo_database(db_path: str = DB_PATH) -> None:
    """创建一个可运行的业务分析 Demo 数据库。"""
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    cursor.execute("DROP TABLE IF EXISTS daily_metrics")
    cursor.execute(
        """
        CREATE TABLE daily_metrics (
            dt TEXT,
            channel TEXT,
            user_type TEXT,
            city_tier TEXT,
            device TEXT,
            campaign TEXT,
            visits INTEGER,
            clicks INTEGER,
            orders INTEGER,
            paying_users INTEGER,
            revenue REAL,
            ad_cost REAL,
            retained_users INTEGER
        )
        """
    )

    channels = ["自然流量", "搜索广告", "信息流广告", "社群", "短视频", "老客召回"]
    user_types = ["新用户", "老用户"]
    city_tiers = ["一线", "新一线", "二线", "三线及以下"]
    devices = ["iOS", "Android", "Web"]
    campaigns = ["无活动", "春季活动", "会员日", "新人券", "大促"]

    today = date.today()
    start_day = today - timedelta(days=90)

    rows = []
    random.seed(42)
    np.random.seed(42)

    for i in range(91):
        current_day = start_day + timedelta(days=i)
        weekday = current_day.weekday()

        for channel in channels:
            for user_type in user_types:
                for city_tier in city_tiers:
                    for device in devices:
                        # 基础流量
                        base_visits = {
                            "自然流量": 2200,
                            "搜索广告": 1500,
                            "信息流广告": 1800,
                            "社群": 800,
                            "短视频": 1600,
                            "老客召回": 900,
                        }[channel]

                        if user_type == "老用户":
                            base_visits *= 0.65
                        if city_tier in ["三线及以下"]:
                            base_visits *= 0.75
                        if device == "Web":
                            base_visits *= 0.55
                        if weekday >= 5:
                            base_visits *= 1.08

                        visits = max(50, int(np.random.normal(base_visits, base_visits * 0.12)))

                        # 活动设置
                        campaign = "无活动"
                        if today - timedelta(days=21) <= current_day <= today - timedelta(days=15):
                            campaign = "会员日"
                        if today - timedelta(days=10) <= current_day <= today - timedelta(days=4):
                            campaign = "大促"
                        if user_type == "新用户" and channel in ["搜索广告", "信息流广告"]:
                            if today - timedelta(days=35) <= current_day <= today - timedelta(days=25):
                                campaign = "新人券"

                        # 点击率
                        ctr = {
                            "自然流量": 0.23,
                            "搜索广告": 0.18,
                            "信息流广告": 0.15,
                            "社群": 0.28,
                            "短视频": 0.16,
                            "老客召回": 0.31,
                        }[channel]

                        if device == "Web":
                            ctr *= 0.9
                        if campaign != "无活动":
                            ctr *= 1.1

                        clicks = int(visits * max(0.03, np.random.normal(ctr, 0.018)))

                        # 下单转化率
                        order_rate = {
                            "自然流量": 0.075,
                            "搜索广告": 0.058,
                            "信息流广告": 0.045,
                            "社群": 0.082,
                            "短视频": 0.050,
                            "老客召回": 0.096,
                        }[channel]

                        if user_type == "老用户":
                            order_rate *= 1.35
                        if city_tier == "一线":
                            order_rate *= 1.12
                        if city_tier == "三线及以下":
                            order_rate *= 0.88
                        if campaign in ["会员日", "新人券", "大促"]:
                            order_rate *= 1.18

                        # 制造一个最近一周的异常：搜索广告 + 新用户 + Android 转化率下降
                        if current_day >= today - timedelta(days=7):
                            if channel == "搜索广告" and user_type == "新用户" and device == "Android":
                                order_rate *= 0.55

                        # 制造另一个异常：最近一周信息流广告成本上升
                        cost_multiplier = 1.0
                        if current_day >= today - timedelta(days=7) and channel == "信息流广告":
                            cost_multiplier = 1.45

                        orders = int(clicks * max(0.005, np.random.normal(order_rate, 0.008)))
                        paying_users = max(1, int(orders * np.random.uniform(0.82, 0.96)))

                        avg_order_value = {
                            "自然流量": 120,
                            "搜索广告": 105,
                            "信息流广告": 95,
                            "社群": 135,
                            "短视频": 98,
                            "老客召回": 145,
                        }[channel]

                        if user_type == "老用户":
                            avg_order_value *= 1.18
                        if campaign == "大促":
                            avg_order_value *= 0.92

                        revenue = round(orders * np.random.normal(avg_order_value, 12), 2)

                        cpc = {
                            "自然流量": 0.0,
                            "搜索广告": 1.8,
                            "信息流广告": 1.35,
                            "社群": 0.4,
                            "短视频": 1.1,
                            "老客召回": 0.6,
                        }[channel]
                        ad_cost = round(clicks * cpc * cost_multiplier, 2)

                        retention_rate = 0.22 if user_type == "新用户" else 0.48
                        if current_day >= today - timedelta(days=7) and user_type == "新用户":
                            retention_rate *= 0.82
                        retained_users = int(paying_users * max(0.02, np.random.normal(retention_rate, 0.03)))

                        rows.append(
                            (
                                current_day.isoformat(),
                                channel,
                                user_type,
                                city_tier,
                                device,
                                campaign,
                                visits,
                                clicks,
                                orders,
                                paying_users,
                                revenue,
                                ad_cost,
                                retained_users,
                            )
                        )

    cursor.executemany(
        """
        INSERT INTO daily_metrics VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        rows,
    )
    conn.commit()
    conn.close()


# =============================
# 2. 数据结构
# =============================

@dataclass
class UserQuestion:
    raw_text: str
    metric: str
    time_range: str
    comparison_range: str
    dimensions: List[str]
    intent: str


@dataclass
class AnalysisPlan:
    question: UserQuestion
    steps: List[str]
    sql_tasks: List[Dict[str, Any]]


@dataclass
class SQLResult:
    task_name: str
    sql: str
    dataframe: pd.DataFrame


@dataclass
class Insight:
    title: str
    description: str
    evidence: Dict[str, Any] = field(default_factory=dict)
    severity: str = "medium"


@dataclass
class AnalysisReport:
    question: str
    summary: str
    key_metrics: pd.DataFrame
    insights: List[Insight]
    recommendations: List[str]
    risk_notes: List[str]
    sql_results: List[SQLResult]


# =============================
# 3. 数据库连接器
# =============================

class SQLiteConnector:
    def __init__(self, db_path: str = DB_PATH):
        self.db_path = db_path

    def query(self, sql: str) -> pd.DataFrame:
        conn = sqlite3.connect(self.db_path)
        try:
            return pd.read_sql_query(sql, conn)
        finally:
            conn.close()

    def get_schema(self) -> pd.DataFrame:
        sql = "PRAGMA table_info(daily_metrics)"
        return self.query(sql)


# =============================
# 4. 指标 Agent
# =============================

class MetricAgent:
    """负责识别指标，并维护统一指标口径。"""

    METRIC_ALIASES = {
        "conversion_rate": ["转化率", "下单率", "购买率", "订单转化"],
        "gmv": ["gmv", "GMV", "销售额", "收入", "营收", "成交额"],
        "roi": ["roi", "ROI", "投产比", "投入产出比"],
        "retention_rate": ["留存", "留存率", "新用户留存"],
        "visits": ["访问", "访问量", "流量", "UV", "uv"],
        "orders": ["订单", "订单量", "下单数"],
        "aov": ["客单价", "平均订单金额", "件单价"],
    }

    METRIC_SQL = {
        "conversion_rate": "CAST(SUM(orders) AS REAL) / NULLIF(SUM(visits), 0)",
        "gmv": "SUM(revenue)",
        "roi": "SUM(revenue) / NULLIF(SUM(ad_cost), 0)",
        "retention_rate": "CAST(SUM(retained_users) AS REAL) / NULLIF(SUM(paying_users), 0)",
        "visits": "SUM(visits)",
        "orders": "SUM(orders)",
        "aov": "SUM(revenue) / NULLIF(SUM(orders), 0)",
    }

    METRIC_DISPLAY = {
        "conversion_rate": "转化率",
        "gmv": "GMV/收入",
        "roi": "ROI",
        "retention_rate": "留存率",
        "visits": "访问量",
        "orders": "订单量",
        "aov": "客单价",
    }

    def identify_metric(self, text: str) -> str:
        lower = text.lower()
        for metric, aliases in self.METRIC_ALIASES.items():
            for alias in aliases:
                if alias.lower() in lower:
                    return metric
        return "conversion_rate"

    def metric_expression(self, metric: str) -> str:
        return self.METRIC_SQL.get(metric, self.METRIC_SQL["conversion_rate"])

    def metric_name(self, metric: str) -> str:
        return self.METRIC_DISPLAY.get(metric, metric)


# =============================
# 5. 问题理解 Agent
# =============================

class QuestionUnderstandingAgent:
    """把用户自然语言问题解析成结构化分析请求。"""

    def __init__(self, metric_agent: MetricAgent):
        self.metric_agent = metric_agent

    def parse(self, text: str) -> UserQuestion:
        metric = self.metric_agent.identify_metric(text)
        time_range, comparison_range = self._parse_time_range(text)
        dimensions = self._parse_dimensions(text)
        intent = self._parse_intent(text)
        return UserQuestion(
            raw_text=text,
            metric=metric,
            time_range=time_range,
            comparison_range=comparison_range,
            dimensions=dimensions,
            intent=intent,
        )

    def _parse_time_range(self, text: str) -> Tuple[str, str]:
        if "昨天" in text:
            return "yesterday", "previous_day"
        if "最近一周" in text or "近一周" in text or "上周" in text or "这周" in text:
            return "last_7_days", "previous_7_days"
        if "最近两周" in text or "近两周" in text:
            return "last_14_days", "previous_14_days"
        if "最近一个月" in text or "近一个月" in text or "本月" in text:
            return "last_30_days", "previous_30_days"
        if "活动" in text or "大促" in text:
            return "last_7_days", "previous_7_days"
        return "last_7_days", "previous_7_days"

    def _parse_dimensions(self, text: str) -> List[str]:
        mapping = {
            "渠道": "channel",
            "来源": "channel",
            "用户": "user_type",
            "新用户": "user_type",
            "老用户": "user_type",
            "城市": "city_tier",
            "地域": "city_tier",
            "设备": "device",
            "安卓": "device",
            "Android": "device",
            "iOS": "device",
            "活动": "campaign",
        }
        dims = []
        for key, value in mapping.items():
            if key in text and value not in dims:
                dims.append(value)
        if not dims:
            dims = ["channel", "user_type", "device", "campaign"]
        return dims

    def _parse_intent(self, text: str) -> str:
        if any(word in text for word in ["为什么", "原因", "归因", "下降", "上涨", "波动", "异常"]):
            return "root_cause_analysis"
        if any(word in text for word in ["复盘", "活动", "ROI", "roi", "效果"]):
            return "campaign_review"
        if any(word in text for word in ["周报", "日报", "报告"]):
            return "report_generation"
        return "general_analysis"


# =============================
# 6. 计划 Agent
# =============================

class PlanningAgent:
    """把一个业务问题拆解成可执行的长链分析计划。"""

    def __init__(self, metric_agent: MetricAgent):
        self.metric_agent = metric_agent

    def create_plan(self, question: UserQuestion) -> AnalysisPlan:
        metric_name = self.metric_agent.metric_name(question.metric)

        steps = [
            f"识别核心指标：{metric_name}",
            "确认分析时间范围与对比周期",
            "查询整体指标表现，计算当前周期与对比周期的变化幅度",
            "按多个业务维度拆解指标，识别贡献最大的异常维度",
            "结合访问量、点击、订单、收入、成本等辅助指标进行归因",
            "生成结构化结论、风险提示和下一步建议",
        ]

        sql_tasks = [
            {
                "name": "overall_metric",
                "description": "查询当前周期与对比周期的整体指标",
                "dimension": None,
            }
        ]

        for dim in question.dimensions:
            sql_tasks.append(
                {
                    "name": f"breakdown_by_{dim}",
                    "description": f"按 {dim} 拆解核心指标",
                    "dimension": dim,
                }
            )

        return AnalysisPlan(question=question, steps=steps, sql_tasks=sql_tasks)


# =============================
# 7. SQL Agent
# =============================

class SQLAgent:
    """负责 SQL 生成和执行。"""

    def __init__(self, connector: SQLiteConnector, metric_agent: MetricAgent):
        self.connector = connector
        self.metric_agent = metric_agent

    def run_plan(self, plan: AnalysisPlan) -> List[SQLResult]:
        results = []
        for task in plan.sql_tasks:
            sql = self.generate_sql(plan.question, task)
            df = self.connector.query(sql)
            results.append(SQLResult(task_name=task["name"], sql=sql, dataframe=df))
        return results

    def generate_sql(self, question: UserQuestion, task: Dict[str, Any]) -> str:
        metric_expr = self.metric_agent.metric_expression(question.metric)
        current_start, current_end, previous_start, previous_end = self._date_window(question.time_range)
        dimension = task.get("dimension")

        base_metrics = """
            SUM(visits) AS visits,
            SUM(clicks) AS clicks,
            SUM(orders) AS orders,
            SUM(paying_users) AS paying_users,
            SUM(revenue) AS revenue,
            SUM(ad_cost) AS ad_cost,
            SUM(retained_users) AS retained_users,
            CAST(SUM(orders) AS REAL) / NULLIF(SUM(visits), 0) AS conversion_rate,
            SUM(revenue) / NULLIF(SUM(ad_cost), 0) AS roi,
            CAST(SUM(retained_users) AS REAL) / NULLIF(SUM(paying_users), 0) AS retention_rate,
            SUM(revenue) / NULLIF(SUM(orders), 0) AS aov
        """

        if dimension is None:
            sql = f"""
            WITH period_data AS (
                SELECT
                    CASE
                        WHEN dt >= '{current_start}' AND dt <= '{current_end}' THEN 'current'
                        WHEN dt >= '{previous_start}' AND dt <= '{previous_end}' THEN 'previous'
                    END AS period,
                    {base_metrics},
                    {metric_expr} AS target_metric
                FROM daily_metrics
                WHERE (dt >= '{current_start}' AND dt <= '{current_end}')
                   OR (dt >= '{previous_start}' AND dt <= '{previous_end}')
                GROUP BY period
            )
            SELECT * FROM period_data WHERE period IS NOT NULL
            """
        else:
            sql = f"""
            WITH current_period AS (
                SELECT
                    {dimension} AS dimension_value,
                    {base_metrics},
                    {metric_expr} AS target_metric
                FROM daily_metrics
                WHERE dt >= '{current_start}' AND dt <= '{current_end}'
                GROUP BY {dimension}
            ),
            previous_period AS (
                SELECT
                    {dimension} AS dimension_value,
                    {base_metrics},
                    {metric_expr} AS target_metric
                FROM daily_metrics
                WHERE dt >= '{previous_start}' AND dt <= '{previous_end}'
                GROUP BY {dimension}
            )
            SELECT
                c.dimension_value,
                c.target_metric AS current_metric,
                p.target_metric AS previous_metric,
                c.target_metric - p.target_metric AS absolute_change,
                CASE
                    WHEN p.target_metric IS NULL OR p.target_metric = 0 THEN NULL
                    ELSE (c.target_metric - p.target_metric) / p.target_metric
                END AS relative_change,
                c.visits AS current_visits,
                p.visits AS previous_visits,
                c.clicks AS current_clicks,
                p.clicks AS previous_clicks,
                c.orders AS current_orders,
                p.orders AS previous_orders,
                c.revenue AS current_revenue,
                p.revenue AS previous_revenue,
                c.ad_cost AS current_ad_cost,
                p.ad_cost AS previous_ad_cost,
                c.conversion_rate AS current_conversion_rate,
                p.conversion_rate AS previous_conversion_rate,
                c.roi AS current_roi,
                p.roi AS previous_roi,
                c.retention_rate AS current_retention_rate,
                p.retention_rate AS previous_retention_rate,
                c.aov AS current_aov,
                p.aov AS previous_aov
            FROM current_period c
            LEFT JOIN previous_period p ON c.dimension_value = p.dimension_value
            ORDER BY ABS(relative_change) DESC
            """

        return self._clean_sql(sql)

    def _date_window(self, time_range: str) -> Tuple[str, str, str, str]:
        today = date.today()

        if time_range == "yesterday":
            current_start = today - timedelta(days=1)
            current_end = today - timedelta(days=1)
            previous_start = today - timedelta(days=2)
            previous_end = today - timedelta(days=2)
        elif time_range == "last_14_days":
            current_start = today - timedelta(days=13)
            current_end = today
            previous_start = today - timedelta(days=27)
            previous_end = today - timedelta(days=14)
        elif time_range == "last_30_days":
            current_start = today - timedelta(days=29)
            current_end = today
            previous_start = today - timedelta(days=59)
            previous_end = today - timedelta(days=30)
        else:
            current_start = today - timedelta(days=6)
            current_end = today
            previous_start = today - timedelta(days=13)
            previous_end = today - timedelta(days=7)

        return (
            current_start.isoformat(),
            current_end.isoformat(),
            previous_start.isoformat(),
            previous_end.isoformat(),
        )

    def _clean_sql(self, sql: str) -> str:
        return re.sub(r"\n\s+", "\n", sql.strip())


# =============================
# 8. 分析 Agent
# =============================

class AnalysisAgent:
    """负责异常识别、多维归因和洞察生成。"""

    def __init__(self, metric_agent: MetricAgent):
        self.metric_agent = metric_agent

    def analyze(self, question: UserQuestion, sql_results: List[SQLResult]) -> Tuple[pd.DataFrame, List[Insight]]:
        overall = self._get_result(sql_results, "overall_metric")
        key_metrics = self._build_key_metrics(overall, question.metric)
        insights = []

        direction = self._metric_direction(key_metrics)
        metric_name = self.metric_agent.metric_name(question.metric)

        current_value = float(key_metrics.loc[0, "当前周期"])
        previous_value = float(key_metrics.loc[0, "对比周期"])
        change_rate = float(key_metrics.loc[0, "变化率"])

        if abs(change_rate) >= 0.05:
            insights.append(
                Insight(
                    title=f"{metric_name}出现明显{direction}",
                    description=(
                        f"当前周期{metric_name}为 {self._format_metric(question.metric, current_value)}，"
                        f"对比周期为 {self._format_metric(question.metric, previous_value)}，"
                        f"变化幅度为 {change_rate:.2%}。"
                    ),
                    evidence={
                        "current": current_value,
                        "previous": previous_value,
                        "change_rate": change_rate,
                    },
                    severity="high" if abs(change_rate) >= 0.15 else "medium",
                )
            )
        else:
            insights.append(
                Insight(
                    title=f"{metric_name}整体较稳定",
                    description=f"当前周期与对比周期相比，{metric_name}变化幅度为 {change_rate:.2%}，未出现特别明显的整体异常。",
                    evidence={"change_rate": change_rate},
                    severity="low",
                )
            )

        for result in sql_results:
            if result.task_name.startswith("breakdown_by_"):
                dim = result.task_name.replace("breakdown_by_", "")
                insights.extend(self._analyze_dimension(question, dim, result.dataframe))

        insights.extend(self._cross_metric_insights(sql_results))
        return key_metrics, insights

    def _get_result(self, sql_results: List[SQLResult], task_name: str) -> SQLResult:
        for result in sql_results:
            if result.task_name == task_name:
                return result
        raise ValueError(f"Cannot find SQL result: {task_name}")

    def _build_key_metrics(self, overall: SQLResult, target_metric: str) -> pd.DataFrame:
        df = overall.dataframe.copy()
        current = df[df["period"] == "current"].iloc[0]
        previous = df[df["period"] == "previous"].iloc[0]
        current_value = current["target_metric"]
        previous_value = previous["target_metric"]
        change = current_value - previous_value
        change_rate = change / previous_value if previous_value else np.nan

        return pd.DataFrame(
            [
                {
                    "指标": target_metric,
                    "当前周期": current_value,
                    "对比周期": previous_value,
                    "绝对变化": change,
                    "变化率": change_rate,
                    "当前访问量": current["visits"],
                    "对比访问量": previous["visits"],
                    "当前订单量": current["orders"],
                    "对比订单量": previous["orders"],
                    "当前收入": current["revenue"],
                    "对比收入": previous["revenue"],
                    "当前广告成本": current["ad_cost"],
                    "对比广告成本": previous["ad_cost"],
                }
            ]
        )

    def _metric_direction(self, key_metrics: pd.DataFrame) -> str:
        change_rate = float(key_metrics.loc[0, "变化率"])
        if change_rate > 0:
            return "上升"
        if change_rate < 0:
            return "下降"
        return "持平"

    def _analyze_dimension(self, question: UserQuestion, dimension: str, df: pd.DataFrame) -> List[Insight]:
        insights = []
        if df.empty:
            return insights

        metric_name = self.metric_agent.metric_name(question.metric)
        dim_name = self._dimension_name(dimension)
        temp = df.copy()
        temp["relative_change"] = temp["relative_change"].replace([np.inf, -np.inf], np.nan)
        temp = temp.dropna(subset=["relative_change"])
        if temp.empty:
            return insights

        # 找到变化最大的维度
        worst = temp.sort_values("relative_change").iloc[0]
        best = temp.sort_values("relative_change", ascending=False).iloc[0]

        if worst["relative_change"] <= -0.08:
            insights.append(
                Insight(
                    title=f"{dim_name}维度中，{worst['dimension_value']}拖累最明显",
                    description=(
                        f"按{dim_name}拆解后，{worst['dimension_value']}的{metric_name}下降最明显，"
                        f"从 {self._format_metric(question.metric, worst['previous_metric'])} "
                        f"变为 {self._format_metric(question.metric, worst['current_metric'])}，"
                        f"变化幅度为 {worst['relative_change']:.2%}。"
                    ),
                    evidence=worst.to_dict(),
                    severity="high" if worst["relative_change"] <= -0.18 else "medium",
                )
            )

        if best["relative_change"] >= 0.08:
            insights.append(
                Insight(
                    title=f"{dim_name}维度中，{best['dimension_value']}表现较好",
                    description=(
                        f"{best['dimension_value']}的{metric_name}提升明显，"
                        f"从 {self._format_metric(question.metric, best['previous_metric'])} "
                        f"变为 {self._format_metric(question.metric, best['current_metric'])}，"
                        f"变化幅度为 {best['relative_change']:.2%}。"
                    ),
                    evidence=best.to_dict(),
                    severity="low",
                )
            )

        # 辅助指标归因
        if "current_visits" in temp.columns and "current_orders" in temp.columns:
            temp["visits_change"] = (temp["current_visits"] - temp["previous_visits"]) / temp["previous_visits"].replace(0, np.nan)
            temp["orders_change"] = (temp["current_orders"] - temp["previous_orders"]) / temp["previous_orders"].replace(0, np.nan)

            possible = temp[(temp["relative_change"] < -0.05) & (temp["visits_change"] > 0)]
            if not possible.empty:
                row = possible.sort_values("relative_change").iloc[0]
                insights.append(
                    Insight(
                        title=f"{row['dimension_value']}可能存在流量质量问题",
                        description=(
                            f"{dim_name}={row['dimension_value']} 的访问量上升 {row['visits_change']:.2%}，"
                            f"但{metric_name}下降 {row['relative_change']:.2%}。这通常说明流量增长没有转化为订单，"
                            f"需要进一步检查投放人群、落地页体验或活动承接链路。"
                        ),
                        evidence=row.to_dict(),
                        severity="high",
                    )
                )

        return insights

    def _cross_metric_insights(self, sql_results: List[SQLResult]) -> List[Insight]:
        insights = []
        channel_result = None
        for result in sql_results:
            if result.task_name == "breakdown_by_channel":
                channel_result = result
                break

        if channel_result is None or channel_result.dataframe.empty:
            return insights

        df = channel_result.dataframe.copy()
        if "current_ad_cost" not in df.columns:
            return insights

        df["cost_change"] = (df["current_ad_cost"] - df["previous_ad_cost"]) / df["previous_ad_cost"].replace(0, np.nan)
        df["revenue_change"] = (df["current_revenue"] - df["previous_revenue"]) / df["previous_revenue"].replace(0, np.nan)
        df["roi_change"] = (df["current_roi"] - df["previous_roi"]) / df["previous_roi"].replace(0, np.nan)

        risky = df[(df["cost_change"] > 0.15) & (df["roi_change"] < -0.08)]
        if not risky.empty:
            row = risky.sort_values("roi_change").iloc[0]
            insights.append(
                Insight(
                    title=f"{row['dimension_value']}成本上升但 ROI 下降",
                    description=(
                        f"{row['dimension_value']}广告成本上升 {row['cost_change']:.2%}，"
                        f"但 ROI 下降 {row['roi_change']:.2%}。建议检查该渠道投放策略、出价、人群包和素材表现。"
                    ),
                    evidence=row.to_dict(),
                    severity="high",
                )
            )

        return insights

    def _dimension_name(self, dimension: str) -> str:
        mapping = {
            "channel": "渠道",
            "user_type": "用户类型",
            "city_tier": "城市等级",
            "device": "设备",
            "campaign": "活动",
        }
        return mapping.get(dimension, dimension)

    def _format_metric(self, metric: str, value: Any) -> str:
        if value is None or pd.isna(value):
            return "N/A"
        value = float(value)
        if metric in ["conversion_rate", "retention_rate"]:
            return f"{value:.2%}"
        if metric in ["gmv"]:
            return f"{value:,.0f}"
        if metric in ["roi", "aov"]:
            return f"{value:.2f}"
        return f"{value:,.0f}"


# =============================
# 9. 报告 Agent
# =============================

class ReportAgent:
    """把分析结果组织为可读报告。"""

    def __init__(self, metric_agent: MetricAgent):
        self.metric_agent = metric_agent

    def generate(
        self,
        question: UserQuestion,
        key_metrics: pd.DataFrame,
        insights: List[Insight],
        sql_results: List[SQLResult],
    ) -> AnalysisReport:
        metric_name = self.metric_agent.metric_name(question.metric)
        change_rate = float(key_metrics.loc[0, "变化率"])
        direction = "上升" if change_rate > 0 else "下降" if change_rate < 0 else "持平"

        summary = (
            f"本次分析围绕“{question.raw_text}”展开。"
            f"核心指标为{metric_name}，当前周期相比对比周期整体{direction} {abs(change_rate):.2%}。"
            f"Agent 进一步按渠道、用户类型、设备、活动等维度拆解，识别出主要异常来源，"
            f"并结合访问量、订单量、收入、广告成本、ROI 等辅助指标进行归因。"
        )

        recommendations = self._make_recommendations(question, insights)
        risk_notes = [
            "当前报告基于 Demo 数据库生成，真实落地时需要接入企业生产数据仓库或 BI 系统。",
            "对于经营决策、预算调整、核心指标口径变更等场景，建议保留人工复核节点。",
            "若存在埋点变更、数据延迟、活动配置变更等外部因素，需要结合业务日志进一步验证。",
        ]

        return AnalysisReport(
            question=question.raw_text,
            summary=summary,
            key_metrics=key_metrics,
            insights=insights,
            recommendations=recommendations,
            risk_notes=risk_notes,
            sql_results=sql_results,
        )

    def render_markdown(self, report: AnalysisReport) -> str:
        lines = []
        lines.append("# 业务数据分析 Agent 报告")
        lines.append("")
        lines.append(f"## 1. 用户问题")
        lines.append(report.question)
        lines.append("")
        lines.append("## 2. 核心结论")
        lines.append(report.summary)
        lines.append("")
        lines.append("## 3. 关键指标")
        display_df = report.key_metrics.copy()
        for col in ["当前周期", "对比周期", "绝对变化", "变化率"]:
            if col in display_df.columns:
                if col == "变化率":
                    display_df[col] = display_df[col].apply(lambda x: f"{x:.2%}" if pd.notna(x) else "N/A")
                else:
                    display_df[col] = display_df[col].apply(lambda x: f"{x:,.4f}" if isinstance(x, float) else x)
        lines.append(tabulate(display_df, headers="keys", tablefmt="github", showindex=False))
        lines.append("")
        lines.append("## 4. 主要洞察")
        for i, insight in enumerate(report.insights, 1):
            lines.append(f"### {i}. {insight.title}")
            lines.append(f"- 严重程度：{insight.severity}")
            lines.append(f"- 说明：{insight.description}")
            lines.append("")
        lines.append("## 5. 行动建议")
        for i, rec in enumerate(report.recommendations, 1):
            lines.append(f"{i}. {rec}")
        lines.append("")
        lines.append("## 6. 风险提示")
        for note in report.risk_notes:
            lines.append(f"- {note}")
        lines.append("")
        lines.append("## 7. SQL 查询记录")
        for result in report.sql_results:
            lines.append(f"### {result.task_name}")
            lines.append("```sql")
            lines.append(result.sql)
            lines.append("```")
            lines.append("")
        return "\n".join(lines)

    def _make_recommendations(self, question: UserQuestion, insights: List[Insight]) -> List[str]:
        recs = []
        text = " ".join([insight.title + insight.description for insight in insights])

        if "流量质量" in text:
            recs.append("优先检查访问量增长但转化下降的渠道，重点核对投放人群、关键词、素材和落地页承接是否匹配。")
        if "ROI" in text or "成本上升" in text:
            recs.append("对成本上升但 ROI 下降的渠道进行预算收缩或精细化分层，暂停低转化素材和人群包。")
        if "Android" in text or "设备" in text:
            recs.append("针对异常设备端进行链路排查，包括页面加载速度、支付流程、版本兼容性和埋点准确性。")
        if "新用户" in text:
            recs.append("检查新用户首购路径和权益配置，关注新人券领取、使用门槛、落地页引导和注册登录流程。")
        if "活动" in text:
            recs.append("复盘活动曝光、点击、下单和支付各环节漏斗，判断问题是活动吸引力不足还是承接链路损耗。")

        recs.append("建立该指标的每日监控和异常告警规则，当波动超过历史均值一定阈值时自动触发归因分析。")
        recs.append("将本次分析中确认有效的维度和口径固化到指标库，避免后续分析重复确认口径。")

        # 去重并保持顺序
        unique = []
        for item in recs:
            if item not in unique:
                unique.append(item)
        return unique


# =============================
# 10. 总控 Orchestrator
# =============================

class DataAnalysisAgentOrchestrator:
    """总控 Agent：负责调度各个子 Agent。"""

    def __init__(self, db_path: str = DB_PATH):
        self.connector = SQLiteConnector(db_path)
        self.metric_agent = MetricAgent()
        self.question_agent = QuestionUnderstandingAgent(self.metric_agent)
        self.planning_agent = PlanningAgent(self.metric_agent)
        self.sql_agent = SQLAgent(self.connector, self.metric_agent)
        self.analysis_agent = AnalysisAgent(self.metric_agent)
        self.report_agent = ReportAgent(self.metric_agent)

    def run(self, user_question: str) -> AnalysisReport:
        # 1. 问题理解
        parsed_question = self.question_agent.parse(user_question)

        # 2. 分析计划
        plan = self.planning_agent.create_plan(parsed_question)

        # 3. SQL 查询
        sql_results = self.sql_agent.run_plan(plan)

        # 4. 异常检测与归因
        key_metrics, insights = self.analysis_agent.analyze(parsed_question, sql_results)

        # 5. 报告生成
        report = self.report_agent.generate(parsed_question, key_metrics, insights, sql_results)
        return report


# =============================
# 11. CLI 入口
# =============================

def print_project_architecture() -> None:
    print("\n" + "=" * 80)
    print("业务数据分析 Agent 架构")
    print("=" * 80)
    print(
        """
用户问题
  ↓
QuestionUnderstandingAgent：理解问题，识别指标、时间范围、分析意图
  ↓
PlanningAgent：生成长链分析计划，拆解查询和归因任务
  ↓
SQLAgent：生成 SQL，调用数据库，返回结构化数据
  ↓
AnalysisAgent：异常检测、多维拆解、辅助指标归因
  ↓
ReportAgent：生成结构化分析报告、风险提示和行动建议

包含的核心能力：
- 长链推理：从业务问题拆成指标识别、SQL 查询、多维拆解、归因、报告输出
- 多 Agent 协作：指标 Agent / 问题理解 Agent / 计划 Agent / SQL Agent / 分析 Agent / 报告 Agent
- 工具调用：通过 SQLConnector 调用数据库
- 人工复核：报告中保留 SQL、口径、风险提示，方便业务或数据同学验证
        """.strip()
    )
    print("=" * 80 + "\n")


def run_cli() -> None:
    init_demo_database(DB_PATH)
    print_project_architecture()

    agent = DataAnalysisAgentOrchestrator(DB_PATH)

    examples = [
        "为什么最近一周转化率下降？",
        "这次活动 ROI 是否达标？",
        "最近新用户留存变差的原因是什么？",
        "请生成最近一周的经营分析周报",
    ]

    print("你可以直接输入业务问题，例如：")
    for i, ex in enumerate(examples, 1):
        print(f"{i}. {ex}")
    print("输入 exit 退出。\n")

    while True:
        question = input("请输入你的分析问题：").strip()
        if not question:
            continue
        if question.lower() in ["exit", "quit", "q"]:
            print("已退出。")
            break

        report = agent.run(question)
        markdown = agent.report_agent.render_markdown(report)
        print("\n" + markdown + "\n")

        output_file = "analysis_report.md"
        with open(output_file, "w", encoding="utf-8") as f:
            f.write(markdown)
        print(f"报告已保存到：{output_file}\n")


if __name__ == "__main__":
    run_cli()
