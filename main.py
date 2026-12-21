from fastapi import FastAPI

from routers import auth, market_data, portfolio, trades, watchlists


app = FastAPI(
    title="Paper Trading API",
    version="0.1.0",
)

app.include_router(auth.router)
app.include_router(market_data.router)
app.include_router(portfolio.router)
app.include_router(trades.router)
app.include_router(watchlists.router)