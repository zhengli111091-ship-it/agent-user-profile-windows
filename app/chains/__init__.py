"""Chain layer grouped by page modules."""

from app.chains.applist.page_chain import AppListPageChain
from app.chains.behavior.page_chain import BehaviorPageChain
from app.chains.comprehensive.page_chain import ComprehensivePageChain
from app.chains.credit.page_chain import CreditPageChain

__all__ = [
    "AppListPageChain",
    "BehaviorPageChain",
    "CreditPageChain",
    "ComprehensivePageChain",
]
