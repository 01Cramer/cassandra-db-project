from database import AuctionDatabase
from auction_service import AuctionService

import uuid
from decimal import Decimal
import hashlib
from datetime import datetime
import time


def main():
    try:
        db = AuctionDatabase()
        service = AuctionService(db)

        owner_id = uuid.uuid4()
        user_a = uuid.uuid4()
        user_b = uuid.uuid4()

        auction_hash = service.generate_hash()
        auction_name = f"Komputer_{auction_hash}"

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

        print("\n=== AUCTION STATE AFTER GLOBAL REBUILD ===")
        service.get_snapshot(auction_name)

        print("\nDONE")
    finally:
        print("\n=== CLOSING DATABASE ===")
        db.close()


if __name__ == "__main__":
    main()
