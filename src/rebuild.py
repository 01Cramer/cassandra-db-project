from database import AuctionDatabase
from auction_service import AuctionService

if __name__ == "__main__":
    try:
        db = AuctionDatabase()
        service = AuctionService(db)
        service.rebuild_auctions()
    finally:
        db.close()