import uuid
from decimal import Decimal
from cassandra.util import uuid_from_time
from datetime import datetime
from enum import StrEnum, auto


class EventType(StrEnum):
    CREATE = "AUCTION_CREATED"
    BID = "BID_PLACED"
    BUY = "BUY_NOW"
    END = "AUCTION_ENDED"
    UNKNOWN = auto()

class AuctionState(StrEnum):
    OPEN = "OPEN"
    CLOSED = "CLOSED"
    UNKNOWN = auto()

OPERATION = {
    "insert_lookup": """
        INSERT INTO auction_by_name (
            auction_name,
            auction_id
        ) VALUES (%s, %s)
""",
    "insert_event": """
        INSERT INTO auction_events (
            auction_id,
            auction_name,
            event_time,
            event_type,
            user_id,
            amount
        ) VALUES (%s, %s, %s, %s, %s, %s)
""",
    "insert_snapshot": """
        INSERT INTO auction_snapshots (
            auction_id,
            auction_name,
            owner_user_id,
            state,
            highest_bid,
            winner_user_id,
            buy_now_price
        ) VALUES (%s, %s, %s, %s, %s, %s, %s)
""",
    "snapshot_query_bid": """
        SELECT state, highest_bid
        FROM auction_snapshots
        WHERE auction_id = %s
""",
    "update_snapshot": """
        UPDATE auction_snapshots
        SET highest_bid = %s,
            winner_user_id = %s
        WHERE auction_id = %s
""",
    "update_snapshot_on_rebuild": """
        UPDATE auction_snapshots
        SET state = %s,
            highest_bid = %s,
            winner_user_id = %s
        WHERE auction_id = %s
""",
    "snapshot_query_buy_now": """
        SELECT state, buy_now_price
        FROM auction_snapshots
        WHERE auction_id = %s
""",
    "snapshot_query_close_by_owner": """
        SELECT state, owner_user_id, highest_bid
        FROM auction_snapshots
        WHERE auction_id = %s
""",
    "events_query_rebuild": """
        SELECT event_type, user_id, amount
        FROM auction_events
        WHERE auction_id = %s
""",
    "auctions_query": """
        SELECT auction_id
        FROM auction_by_name
""",
    "snapshot_get_query": """
        SELECT *
        FROM auction_snapshots
        WHERE auction_id = %s
"""
}


class AuctionService:
    def __init__(self, db):
        self.db = db
        self.session = db.session
    
    def get_auction_id_by_name(self, auction_name: str):
        query = """
            SELECT auction_id
            FROM auction_by_name
            WHERE auction_name = %s
        """
        row = self.session.execute(query, (auction_name,)).one()
        if row is None:
            raise Exception("Auction not found!")
        return row.auction_id

    def generate_hash(self):
        short_hash = uuid.uuid4().hex[:6]
        return short_hash

    def create_auction(
        self,
        auction_name: str,
        owner_user_id: uuid.UUID,
        buy_now_price: Decimal,
        minimum_price: Decimal):

        auction_id = uuid.uuid4()
        event_time = uuid_from_time(datetime.utcnow())

        insert_lookup = OPERATION["insert_lookup"]
        self.session.execute(
            insert_lookup,
            (
                auction_name,
                auction_id
            )
        )

        insert_event = OPERATION["insert_event"]
        self.session.execute(
            insert_event,
            (
                auction_id,
                auction_name,
                event_time,
                str(EventType.CREATE),
                owner_user_id,
                minimum_price
            )
        )

        insert_snapshot = OPERATION["insert_snapshot"]
        self.session.execute(
            insert_snapshot,
            (
                auction_id,
                auction_name,
                owner_user_id,
                str(AuctionState.OPEN),
                minimum_price,
                owner_user_id,
                buy_now_price
            )
        )
        return auction_id
    
    def place_bid(
        self,
        auction_name: str,
        user_id: uuid.UUID,
        amount: Decimal):

        auction_id = self.get_auction_id_by_name(auction_name)

        snapshot_query = OPERATION["snapshot_query_bid"]
        snapshot = self.session.execute(snapshot_query, (auction_id,)).one()

        if snapshot is None:
            raise Exception("Auction snapshot missing!")
        
        if snapshot.state != str(AuctionState.OPEN):
            raise Exception("Auction is closed!")
        if amount <= snapshot.highest_bid:
            raise Exception("Bid too low (snapshot check)!")
        
        event_time = uuid_from_time(datetime.utcnow())
        
        insert_event = OPERATION["insert_event"]
        self.session.execute(
            insert_event,
            (
                auction_id,
                auction_name,
                event_time,
                str(EventType.BID),
                user_id,
                amount
            )
        )

        update_snapshot = OPERATION["update_snapshot"]
        self.session.execute(
            update_snapshot,
            (
                amount,
                user_id,
                auction_id
            )
        )

    def buy_now(
        self,
        auction_name: str,
        user_id: uuid.UUID):

        auction_id = self.get_auction_id_by_name(auction_name)

        snapshot_query = OPERATION["snapshot_query_buy_now"]
        snapshot = self.session.execute(snapshot_query, (auction_id,)).one()

        if snapshot is None:
            raise Exception("Auction snapshot missing!")
        
        if snapshot.state != str(AuctionState.OPEN):
            raise Exception("Auction is closed!")
        
        
        event_time = uuid_from_time(datetime.utcnow())
        buy_now_price = snapshot.buy_now_price

        insert_event = OPERATION["insert_event"]
        self.session.execute(
            insert_event,
            (
                auction_id,
                auction_name,
                event_time,
                str(EventType.BUY),
                user_id,
                buy_now_price
            )
        )

        self.close_auction(auction_id, auction_name, user_id, buy_now_price)

    def close_auction(
        self,
        auction_id: uuid.UUID,
        auction_name: str,
        user_id: uuid.UUID,
        amount: Decimal):

        event_time = uuid_from_time(datetime.utcnow())

        insert_event = OPERATION["insert_event"]
        self.session.execute(
            insert_event,
            (
                auction_id,
                auction_name,
                event_time,
                str(EventType.END),
                user_id,
                amount
            )
        )

        self.rebuild_snapshot(auction_id)
    
    def close_auction_by_owner(
        self,
        auction_name: str,
        owner_id: uuid.UUID):

        auction_id = self.get_auction_id_by_name(auction_name)

        snapshot_query = OPERATION["snapshot_query_close_by_owner"]
        snapshot = self.session.execute(snapshot_query, (auction_id,)).one()

        if snapshot is None:
            raise Exception("Auction snapshot missing!")
        
        if snapshot.state != str(AuctionState.OPEN):
            raise Exception("Auction is closed!")
        if snapshot.owner_user_id != owner_id:
            raise Exception("Only owner can close this auction!")
        
        event_time = uuid_from_time(datetime.utcnow())

        insert_event = OPERATION["insert_event"]
        self.session.execute(
            insert_event,
            (
                auction_id,
                auction_name,
                event_time,
                str(EventType.END),
                owner_id,
                snapshot.highest_bid
            )
        )

        self.rebuild_snapshot(auction_id)
    
    def rebuild_snapshot(
        self,
        auction_id: uuid.UUID):

        events_query = OPERATION["events_query_rebuild"]
        events = self.session.execute(
            events_query,
            (
                auction_id,
            )
        )

        highest_bid = Decimal("0")
        winner_user_id = None
        state = str(AuctionState.OPEN)

        for event in events:
            if event.event_type == str(EventType.BID):
                if event.amount > highest_bid:
                    highest_bid = event.amount
                    winner_user_id = event.user_id
            elif event.event_type == str(EventType.BUY):
                highest_bid = event.amount
                winner_user_id = event.user_id
                state = str(AuctionState.CLOSED)
                break
            elif event.event_type == str(EventType.END):
                state = str(AuctionState.CLOSED)
                break
        
        update_snapshot = OPERATION["update_snapshot_on_rebuild"]
        self.session.execute(
            update_snapshot,
            (
                state,
                highest_bid,
                winner_user_id,
                auction_id
            )
        )
        
    def rebuild_auctions(self):
        auctions_query = OPERATION["auctions_query"]
        auctions = self.session.execute(auctions_query)

        for auction in auctions:
            self.rebuild_snapshot(auction.auction_id)
    
    def get_snapshot(self, auction_name: str):
        auction_id = self.get_auction_id_by_name(auction_name)
        
        snapshot_query = OPERATION["snapshot_get_query"]
        snapshot = self.session.execute(snapshot_query, (auction_id,)).one()
        
        auction_state = f"""
            auction_id: {snapshot.auction_id},
            auction_name: {snapshot.auction_name},
            owner_user_id: {snapshot.owner_user_id},
            state: {snapshot.state},
            highest_bid: {snapshot.highest_bid},
            winner_user_id: {snapshot.winner_user_id},
            buy_now_price: {snapshot.buy_now_price}
        """
        print(auction_state)
