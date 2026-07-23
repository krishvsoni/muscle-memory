import asyncio
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import uvicorn


app = FastAPI()

# Define Agents Class


class CreditRequest(BaseModel):
# put the raw text here 
   raw_text: str
# First Agent: Extract financial metrics from the input and simulate a 1-second delay.
# extract_metrics -> monthly income and expenses and financial status

class FinancialAgent:
    async def extract_metrics(self, request: CreditRequest):
        await asyncio.sleep(1)
        return {"monthly_income": 5000, "monthly_expenses": 3000, "financial_status": "good"}


# Second Agent: check the risk and DTI debt per income (put dti condition 0.4, 0.2 and low )
# analyze the risk: exisiting debts and monthly income 
class RiskAgent:
    async def analyze_risk(self,financial_metrics):
        await asyncio.sleep(1)
        dti= financial_metrics["monthly_expenses"]/financial_metrics["monthly_income"] 
        if dti >= 0.4:
            return {"risk_level": "high", "dti": dti}
        elif dti >= 0.2:
            return {"risk_level": "medium", "dti": dti}
        else:
            return {"risk_level": "low", "dti": dti}






# manage both agents call in the managerial agent
# call the sub agents, then run_evaluation 

class ManagerialAgent:
    async def run_evaluation(self, request: CreditRequest):
        financial_agent = FinancialAgent()
        risk_agent = RiskAgent()

        financial_metrics = await financial_agent.extract_metrics(request)
        risk_analysis = await risk_agent.analyze_risk(financial_metrics)

        return {"financial_metrics": financial_metrics, "risk_analysis": risk_analysis}






# Create the orchestrator, run the evaluation, and handle any exceptions.
@app.post("/evaluate-credit")
async def evaluate_credit(request: CreditRequest):
    managerial_agent = ManagerialAgent()
    return await managerial_agent.run_evaluation(request)


if __name__ == "__main__":
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)

