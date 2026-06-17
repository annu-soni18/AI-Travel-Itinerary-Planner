import os
from deepeval import evaluate
from deepeval.metrics import (
    AnswerRelevancyMetric,
    FaithfulnessMetric,
    GEval,
)
from deepeval.test_case import LLMTestCase, LLMTestCaseParams
from deepeval.models.base_model import DeepEvalBaseLLM
from groq import Groq
import json
from src.graph.state import TravelState
from dotenv import load_dotenv
load_dotenv()

# ── Use Groq as the judge model for DeepEval ──
class GroqJudge(DeepEvalBaseLLM):
    def __init__(self):
        self.client = Groq(api_key=os.getenv("GROQ_API_KEY", ""))

    def load_model(self):
        return self.client

    def generate(self, prompt: str) -> str:
        response = self.client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[{"role": "user", "content": prompt}],
            temperature=0,
            max_tokens=512,
        )
        return response.choices[0].message.content

    async def a_generate(self, prompt: str) -> str:
        return self.generate(prompt)

    def get_model_name(self) -> str:
        return "groq/llama-3.3-70b-versatile"

judge = GroqJudge()

def run_evals_node(state: TravelState) -> dict:
    itinerary = state.get("itinerary")
    if not itinerary:
        return {"eval_scores": {}}

    activities     = state.get("activities", [])
    hotel          = state.get("selected_hotel", {})
    transport      = state.get("selected_transport", {})
    budget         = state.get("budget", 0)
    total_cost     = state.get("total_cost", 0)

    # Build retrieval context — what real data the LLM was given
    context = [
        f"Hotel: {hotel.get('name','')} ₹{hotel.get('cost_per_night','')} per night",
        f"Transport: {transport.get('label','')} ₹{transport.get('cost','')}",
        f"Total budget: ₹{budget}",
    ] + [f"Activity: {a['name']}" for a in activities]

    # Build the LLM output as a string
    output = json.dumps(itinerary, indent=2)

    # ── Metric 1: Answer Relevancy ──
    relevancy = AnswerRelevancyMetric(threshold=0.7, model=judge, include_reason=False)

    # ── Metric 2: Faithfulness ──
    faithfulness = FaithfulnessMetric(threshold=0.7, model=judge, include_reason=False)

    # ── Metric 3: Budget Adherence (custom GEval) ──
    budget_adherence = GEval(
        name="Budget Adherence",
        criteria=f"The itinerary total cost must not exceed ₹{budget}. "
                 f"The actual total is ₹{total_cost}. "
                 "Score 1.0 if within budget, 0.0 if over budget, proportional otherwise.",
        evaluation_params=[LLMTestCaseParams.ACTUAL_OUTPUT],
        model=judge,
        threshold=0.7,
    )

    test_case = LLMTestCase(
        input=f"Plan a {state.get('travel_style','')} trip from {state['source_city']} to {state['destination']}",
        actual_output=output,
        retrieval_context=context,
    )

    try:
        relevancy.measure(test_case)
        faithfulness.measure(test_case)
        budget_adherence.measure(test_case)

        return {
            "eval_scores": {
                "answer_relevancy": round(relevancy.score, 2),
                "faithfulness":     round(faithfulness.score, 2),
                "budget_adherence": round(budget_adherence.score, 2),
            }
        }
    except Exception:
        # Evals failing should never break the app
        within = 1.0 if total_cost <= budget else round(budget / total_cost, 2)
        return {
            "eval_scores": {
                "budget_adherence": within,
            }
        }
