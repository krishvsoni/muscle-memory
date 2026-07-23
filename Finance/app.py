# Context: Stream an AI-generated response for a customer's credit offer negotiation,
# including details such as interest rate, loan approval status, and repayment plan.

import asyncio
from fastapi import FastAPI
from fastapi.responses import StreamingResponse
import uvicorn
app = FastAPI()

# Mock AI response about a customer's credit offer.
MOCK_LLM_RESPONSE = "Your loan has been approved with an interest rate of 8.5% per annum. The repayment plan includes monthly installments of $500 for 36 months."



# Create an API endpoint to stream the AI response.
@app.get("/stream-negotiation")
async def stream_negotiation():
    async def generate_chunks():
        words = MOCK_LLM_RESPONSE.split()
        for i in range(0, len(words), 3):
            chunk = " ".join(words[i:i+3]) + " "
            yield chunk
            await asyncio.sleep(0.15)

    headers = {"Cache-Control": "no-cache"}
    return StreamingResponse(generate_chunks(), media_type="text/plain", headers=headers)


if __name__ == "__main__":
    # Run the app directly using the `app` instance.
    # Pass the app object to uvicorn.run to avoid importing the wrong module name.
    uvicorn.run(app, host="127.0.0.1", port=8000)