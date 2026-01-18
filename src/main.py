import uuid
from decimal import Decimal
from database import AuctionDatabase
from auction_service import AuctionService
import time


def main():
    db = AuctionDatabase()
    service = AuctionService(db)

    owner_id = uuid.uuid4()
    user_a = uuid.uuid4()
    user_b = uuid.uuid4()

    auction_name = "Laptop Dell XPS"

    print("\n=== CREATE AUCTION ===")
    service.create_auction(
        auction_name=auction_name,
        owner_user_id=owner_id,
        buy_now_price=Decimal("5000"),
        minimum_price=Decimal("3000")
    )

    print("\n=== PLACE BIDS ===")
    service.place_bid(auction_name, user_a, Decimal("3200"))
    service.place_bid(auction_name, user_b, Decimal("3500"))

    print("\n=== OWNER CLOSES AUCTION ===")
    service.close_auction_by_owner(auction_name, owner_id)

    print("\n=== GLOBAL REBUILD ===")
    time.sleep(5)
    service.rebuild_auctions()

    print("\nDONE")


if __name__ == "__main__":
    main()
