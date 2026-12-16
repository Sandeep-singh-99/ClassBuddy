import asyncio
import re
from datetime import datetime, timezone
import inngest
from app.core import inngest as core_inngest
from app.config import db
from app.models import StudentInsight
from app.dependencies import redis_client
from langchain_core.messages import HumanMessage
from app.ai import industry_graph
from app.schemas.studentInsight import StudentInsightBase


def _slugify(value: str) -> str:
    return re.sub(r"[^a-zA-Z0-9_-]+", "-", value).strip("-").lower() or "default"


@core_inngest.inngest_client.create_function(
    fn_id="generate-student-industry-insight",
    # Trigger on manual event OR every Sunday at midnight
    trigger=[
        inngest.TriggerEvent(event="student/industry.generate"),
        inngest.TriggerCron(cron="0 0 * * 0"),
    ],
)
async def generate_student_insight(ctx: inngest.Context):
    step = ctx.step

    # 1. Cron run: fan out one event per (user_id, industry) instead of looping sequentially
    if ctx.event.name != "student/industry.generate":
        def fetch_all_targets():
            with db.SessionLocal() as session:
                results = session.query(
                    StudentInsight.user_id, StudentInsight.industry
                ).all()
                return [
                    {"user_id": str(r.user_id), "industry": r.industry} for r in results
                ]

        async def fetch_targets():
            return await asyncio.to_thread(fetch_all_targets)

        user_tasks = await step.run("fetch-refresh-targets", fetch_targets)
        if user_tasks:
            events = [
                inngest.Event(
                    name="student/industry.generate",
                    data={"user_id": t["user_id"], "industry": t["industry"]},
                )
                for t in user_tasks
            ]
            await step.send_event("fan-out-industry-insights", events)
        return {"status": "fanned_out", "count": len(user_tasks)}

    # 2. Single user + industry execution
    current_user_id = ctx.event.data["user_id"]
    current_industry = ctx.event.data["industry"]
    industry_slug = _slugify(current_industry)
    step_suffix = f"{current_user_id}-{industry_slug}"

    # AI Research Step
    async def run_ai():
        state = {"industry": [HumanMessage(content=current_industry)]}
        async with asyncio.timeout(120):
            result = await industry_graph.industry_graph.ainvoke(
                state,
                config={"configurable": {"thread_id": f"industry:{current_user_id}:{industry_slug}"}},
            )
        content = result["getIndustry"][-1].content
        return StudentInsightBase.model_validate_json(content).model_dump()

    insight_data = await step.run(f"ai-research-{step_suffix}", run_ai)

    # Database Sync Step
    def sync_to_db():
        with db.SessionLocal() as session:
            insight = (
                session.query(StudentInsight)
                .filter(
                    StudentInsight.user_id == current_user_id,
                    StudentInsight.industry == current_industry,
                )
                .first()
            )

            if insight:
                for key, value in insight_data.items():
                    setattr(insight, key, value)
                insight.updated_at = datetime.now(timezone.utc)
            else:
                insight = StudentInsight(
                    user_id=current_user_id,
                    industry=current_industry,
                    **insight_data,
                )
                session.add(insight)

            session.commit()
            return True

    async def persist_insight():
        return await asyncio.to_thread(sync_to_db)

    await step.run(f"db-sync-{step_suffix}", persist_insight)

    # Cache Clear Step
    async def clear_cache():
        return await asyncio.to_thread(
            redis_client.get_redis_client().delete,
            f"student_insights:{current_user_id}",
        )

    await step.run(f"clear-cache-{step_suffix}", clear_cache)
    return {"status": "success", "count": 1, "user_id": current_user_id, "industry": current_industry}
