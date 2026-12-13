from fastapi import FastAPI
from fastapi.responses import RedirectResponse

from app.routers import (
    auth,
    budgets,
    categories,
    export,
    notifications,
    reports,
    transactions,
)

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
app.include_router(reports.router)
app.include_router(export.router)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/", include_in_schema=False)
def root():
    return RedirectResponse("/docs")
