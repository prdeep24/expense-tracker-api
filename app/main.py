from fastapi import FastAPI

from app.routers import auth, budgets, categories, notifications, transactions

app = FastAPI(
    title="Expense Tracker API",
    description="Track income and expenses, set budgets, get reports.",
    version="0.1.0",
)

app.include_router(auth.router)
app.include_router(categories.router)
app.include_router(transactions.router)
app.include_router(budgets.router)
app.include_router(notifications.router)


@app.get("/health")
def health():
    return {"status": "ok"}
