from fastapi import FastAPI

app = FastAPI(
    title="Expense Tracker API",
    description="Track income and expenses, set budgets, get reports.",
    version="0.1.0",
)


@app.get("/health")
def health():
    return {"status": "ok"}
